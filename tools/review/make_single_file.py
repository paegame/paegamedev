#!/usr/bin/env python3
"""make_single_file.py: turn a review page and its stills into ONE self-contained HTML file a reviewer opens anywhere.

Needs:  Python 3.8+; Pillow (`pip install pillow`) to shrink the pictures, else macOS `sips`, else inlined full size.
Fits:   at the end of a verification pass: the captures go into one file that opens offline on a phone or tablet.
Taken:  28 Oct 2026.

    python make_single_file.py page.html --out review.html
    python make_single_file.py page.html --data items=items.json --max 900 --quality 65 --out review.html

What gets inlined, relative to the page's folder:

  * every local <img src="...">, and every url(...) in the page's CSS, as a data: URI;
  * every local <script src="..."> and <link rel="stylesheet" href="..."> as an inline block
    (a page opened from the file system cannot fetch() a JSON file, and a single file has no neighbours);
  * each --data NAME=FILE.json as `window.NAME = {...};`, put where the page has a block
    <!-- DATA --> ... <!-- /DATA --> (or before </head> if it has none). Every string anywhere in that
    JSON that names a picture file next to the page goes into `window.REVIEW_IMG = {path: data URI}`,
    so the page's script shows REVIEW_IMG[path] || path and the same page works both ways.

Each picture is downscaled to at most --max px on its long side (default 1100) and re-encoded as JPEG at
--quality (default 72), unless the original is already smaller as it was. Remote URLs are left alone. The
report ends with the file's size; past about 60 MB a phone struggles, so the tool says to shrink further.
"""
import argparse
import base64
import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile

PIC_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")


def shrink(path, max_px, quality):
    """(mime, bytes) for the picture, downscaled when that helps."""
    orig_mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        orig = f.read()
    blob = None
    try:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("RGB")
            if max(im.size) > max_px:
                im.thumbnail((max_px, max_px))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=quality, optimize=True)
            blob = buf.getvalue()
    except ImportError:
        if shutil.which("sips"):
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "x.jpg")
                probe = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path],
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                dims = [int(x) for x in re.findall(r"pixel(?:Width|Height):\s*(\d+)", probe.stdout)]
                size = ["-Z", str(max_px)] if (not dims or max(dims) > max_px) else []  # -Z also enlarges
                r = subprocess.run(["sips"] + size + ["-s", "format", "jpeg", "-s", "formatOptions", str(quality),
                                                      path, "--out", out],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if r.returncode == 0 and os.path.isfile(out):
                    with open(out, "rb") as f:
                        blob = f.read()
    except Exception as e:  # an unreadable picture is inlined as it is
        print("  could not shrink %s (%s); inlining it as it is" % (path, e), file=sys.stderr)
    if blob is None or (orig_mime.startswith("image/") and len(orig) <= len(blob)):
        return orig_mime, orig
    return "image/jpeg", blob


def is_local(ref):
    return ref and not re.match(r"(?i)^(?:[a-z][a-z0-9+.-]*:|//|#)", ref)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Write a review page and its pictures as one self-contained HTML file.")
    ap.add_argument("page", help="the review page (HTML)")
    ap.add_argument("--out", required=True, help="the single file to write")
    ap.add_argument("--data", action="append", default=[], metavar="NAME=FILE.json", help="data to inline as window.NAME")
    ap.add_argument("--max", type=int, default=1100, help="longest side of a picture, px (default 1100)")
    ap.add_argument("--quality", type=int, default=72, help="JPEG quality 1-100 (default 72)")
    a = ap.parse_args(argv)

    page_path = os.path.abspath(a.page)
    root = os.path.dirname(page_path)
    with open(page_path, encoding="utf-8") as f:
        page = f.read()
    cache, stats = {}, {"pics": 0, "raw": 0, "missing": 0}

    def data_uri(ref):
        full = os.path.normpath(os.path.join(root, ref.split("?", 1)[0].split("#", 1)[0]))
        if full in cache:
            return cache[full]
        if not os.path.isfile(full):
            stats["missing"] += 1
            print("  missing: %s" % ref, file=sys.stderr)
            return None
        stats["pics"] += 1
        stats["raw"] += os.path.getsize(full)
        mime, blob = shrink(full, a.max, a.quality)
        cache[full] = "data:%s;base64,%s" % (mime, base64.b64encode(blob).decode("ascii"))
        return cache[full]

    def read_local(ref):
        full = os.path.normpath(os.path.join(root, ref))
        try:
            with open(full, encoding="utf-8") as f:
                return f.read()
        except OSError:
            stats["missing"] += 1
            print("  missing: %s" % ref, file=sys.stderr)
            return None

    # 1. data files, and the pictures they name: first, so the page's own DATA block (the loader it uses
    #    when opened beside its files) is replaced before any script is inlined
    parts, img_map = [], {}

    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, str) and v.lower().endswith(PIC_EXT) and is_local(v) and v not in img_map:
            uri = data_uri(v)
            if uri:
                img_map[v] = uri

    for spec in a.data:
        if "=" not in spec:
            raise SystemExit("--data wants NAME=FILE.json, got %r" % spec)
        name, path = spec.split("=", 1)
        if not re.fullmatch(r"[A-Za-z_$][\w$]*", name):
            raise SystemExit("not a JavaScript name: %r" % name)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        walk(data)
        parts.append("window.%s = %s;" % (name, json.dumps(data).replace("</", "<\\/")))
    if parts or img_map:
        parts.insert(0, "window.REVIEW_SINGLE = true;")
        parts.append("window.REVIEW_IMG = %s;" % json.dumps(img_map).replace("</", "<\\/"))
        inline = "<script>\n" + "\n".join(parts) + "\n</script>"
        page, n = re.subn(r"<!-- DATA -->.*?<!-- /DATA -->", lambda m: inline, page, flags=re.S)
        if n == 0:
            page, n = re.subn(r"</head>", lambda m: inline + "\n</head>", page, count=1, flags=re.I)
        if n == 0:
            page = inline + "\n" + page

    # 2. local scripts and stylesheets
    def script(m):
        ref = m.group(2)
        body = read_local(ref) if is_local(ref) else None
        if body is None:
            return m.group(0)
        return "<script%s>\n%s\n</script>" % (m.group(1), body.replace("</script", "<\\/script"))
    page = re.sub(r'<script([^>]*?)\s+src="([^"]+)"[^>]*>\s*</script>', script, page, flags=re.I)

    def style(m):
        ref = m.group(1)
        body = read_local(ref) if is_local(ref) else None
        return m.group(0) if body is None else "<style>\n%s\n</style>" % body
    page = re.sub(r'<link[^>]*rel="stylesheet"[^>]*href="([^"]+)"[^>]*>', style, page, flags=re.I)

    # 3. pictures in the markup, and in the CSS (style blocks and style attributes only)
    def img(m):
        ref = m.group(2)
        uri = data_uri(ref) if is_local(ref) else None
        return m.group(1) + (uri or ref) + m.group(3)
    url_rx = re.compile(r'(url\(["\']?)([^"\')]+)(["\']?\))')
    page = re.sub(r'(<img\b[^>]*?\bsrc=")([^"]+)(")', img, page, flags=re.I)
    page = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + url_rx.sub(img, m.group(2)) + m.group(3),
                  page, flags=re.S | re.I)
    page = re.sub(r'(\bstyle=")([^"]*)(")', lambda m: m.group(1) + url_rx.sub(img, m.group(2)) + m.group(3),
                  page, flags=re.I)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    size = os.path.getsize(a.out)
    print("wrote %s" % a.out)
    print("  %d pictures inlined (%.1f MB on disk before shrinking), %d missing"
          % (stats["pics"], stats["raw"] / 1e6, stats["missing"]))
    print("  size: %.1f MB (%s bytes)" % (size / 1e6, format(size, ",")))
    if size > 60e6:
        print("  that is large for a phone; try --max 800 --quality 60")
    return 1 if stats["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
