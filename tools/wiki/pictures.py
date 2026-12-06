#!/usr/bin/env python3
r"""pictures.py: choose a wiki's pictures by id: numbered contact sheets of the candidates, the pick, and panel finding.

Needs:  Python 3.8+; Pillow (`pip install pillow`) for `sheets` and `panels`; `pick` needs the standard library only.
Fits:   between a picture researcher's candidate list and the build: look at the sheets, pick by id, then look at
        every picked picture at full size before the build.
Taken:  6 Dec 2026, from the developers' own wiki.

    python pictures.py sheets CANDIDATES.json OUTDIR          numbered sheets, six pictures each: "<page> #<n>"
    python pictures.py pick --project DIR CANDIDATES.json ID [ID ...]
                                                              add the picked candidates to <project>/pictures.json
    python pictures.py panels SHEET.png                       the boxes of picture panels on a dark review sheet

CANDIDATES.json, as a researcher writes it:
    {"pages": {"<page id>": [{"path", "caption", "where", "people"?, "group"?}, ...]}}
A candidate's id is "<page id>#<index>", its place in that page's list, counting from 0. `pick` copies the entry
as it is (path, caption, where it was shot, group) onto the end of that page's list in pictures.json, once.

Why by id: a reviewer reading a sheet of six can say "town-lamps #0 and #2" in one line, and nobody retypes a
path. The sheet is for choosing, never for judging a picture: a picture is judged at full size, after the pick.
A panel of a review sheet is never a wiki picture either; `panels` finds where the single frames sit on a sheet so
the frame itself can be found and used instead.
"""
import io
import json
import os
import sys


def load(p):
    with io.open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def sheets(cand, outdir):
    from PIL import Image, ImageDraw
    os.makedirs(outdir, exist_ok=True)
    base = os.path.dirname(os.path.abspath(cand))
    flat = [(page, k, it) for page, items in load(cand).get("pages", {}).items() for k, it in enumerate(items)]
    per, tw, th = 6, 640, 360
    for n, s in enumerate(range(0, len(flat), per)):
        sheet = Image.new("RGB", (tw * 3, (th + 30) * 2), (20, 20, 20))
        dr = ImageDraw.Draw(sheet)
        for i, (page, k, it) in enumerate(flat[s:s + per]):
            x, y = (i % 3) * tw, (i // 3) * (th + 30)
            path = it["path"]
            for root in ("", base, os.path.dirname(base)):
                if os.path.isfile(os.path.join(root, path)):
                    path = os.path.join(root, path)
                    break
            try:
                with Image.open(path) as im:
                    im = im.convert("RGB")
                    im.thumbnail((tw - 8, th - 8))
                    sheet.paste(im, (x + (tw - im.size[0]) // 2, y + 30 + (th - im.size[1]) // 2))
            except Exception as e:
                dr.text((x + 10, y + 60), "CANNOT OPEN: %s" % e, fill=(255, 80, 80))
            dr.text((x + 6, y + 8), "%s #%d%s" % (page, k, "  [people]" if it.get("people") else ""), fill=(255, 230, 120))
        out = os.path.join(outdir, "sheet-%02d.jpg" % n)
        sheet.save(out, quality=82)
        print(out, " ".join("%s#%d" % (p, k) for p, k, _ in flat[s:s + per]))
    return 0


def pick(project, cand, ids):
    pages = load(cand).get("pages", {})
    dst = os.path.join(project, "pictures.json")
    chosen = load(dst) if os.path.isfile(dst) else {}
    added = 0
    for pid in ids:
        page, _, k = pid.partition("#")
        try:
            it = dict(pages[page][int(k)])
        except (KeyError, ValueError, IndexError):
            raise SystemExit("no candidate %s in %s" % (pid, cand))
        it.pop("people", None)
        rows = chosen.setdefault(page, [])
        if any(r.get("path") == it["path"] for r in rows):
            print("already picked:", pid)
            continue
        rows.append(it)
        added += 1
        print("picked", pid, "->", page)
    with io.open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(chosen, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("%d added; %s now lists %d pictures" % (added, dst, sum(len(v) for v in chosen.values())))
    return 0


def runs(mask, minlen):
    out, start = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start >= minlen:
                out.append((start, i))
            start = None
    return out


def panels(path, minw=300, minh=180):
    """Boxes (x0, y0, x1, y1) of picture panels on a sheet whose ground is one flat colour (its top-left pixel)."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        px = im.load()
    bg = px[2, 2]
    differs = [[sum(abs(px[x, y][c] - bg[c]) for c in range(3)) > 30 for x in range(w)] for y in range(h)]
    cols = [sum(differs[y][x] for y in range(h)) / h > 0.25 for x in range(w)]
    boxes = []
    for x0, x1 in runs(cols, minw):
        rows = [sum(differs[y][x0:x1]) / (x1 - x0) > 0.5 for y in range(h)]
        for y0, y1 in runs(rows, minh):
            boxes.append((x0, y0, x1, y1))
    print(im.size, boxes)
    return 0


def beside(path, isdir=False):
    """A path as given, else the same path taken from this script's folder (as build.py reads --project)."""
    here = os.path.dirname(os.path.abspath(__file__))
    found = os.path.isdir(path) if isdir else os.path.isfile(path)
    return path if found else os.path.join(here, path)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argv[1:]
    if len(a) >= 3 and a[0] == "sheets":
        return sheets(beside(a[1]), a[2])
    if len(a) >= 5 and a[0] == "pick" and a[1] == "--project":
        return pick(beside(a[2], isdir=True), beside(a[3]), a[4:])
    if len(a) >= 2 and a[0] == "panels":
        return panels(a[1])
    print(__doc__)
    return 0 if a and a[0] in ("-h", "--help") else 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
