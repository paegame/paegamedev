#!/usr/bin/env python3
r"""build.py: build a game's wiki as a static site from an outline, fact files, page notes and a picture list.

Needs:  Python 3.8+, standard library only; Pillow (`pip install pillow`) to resize pictures, else they are copied.
Fits:   the last step of every research or update pass: the whole site is rebuilt from its sources, never edited.
Taken:  6 Dec 2026, from the builder of the developers' own wiki.

    python build.py --project example                      # builds example/site
    python build.py --project DIR --out SITE [--strict]

A project is a folder:

    wiki.json        the settings: title, subtitle, intro, footer, the statuses and their words, which page fields
                     show in the grey box, whether priorities and the tracker page show, picture sizes
    outline.json     {"pages": [{"id", "title", "parent"?, "summary"?, "facts"?, "status"?, "detail"?, ...}]}
    facts/*.md       the researchers' fact files: one "## Heading" per item, a "- **Status:** BUILT" line
    notes/<id>.md    a page's own text in Markdown, written by an update pass; notes/index.md for the home page
    pictures.json    {"<page id>": [{"path", "caption", "group"?, "where"?, "wide"?, "crop"?}]}
                     ("crop": [left, top, right, bottom] in the source's pixels, to cut a screen's panels away;
                     it needs Pillow)

A page names its facts as "<facts file without .md>#<item heading>"; the heading is matched exactly, then by its
start, then anywhere (researchers add words to headings), and every miss is printed. A page's status comes from the
outline, else from its facts item, else "Section" when it has child pages. Facts render under their own heading
after the page's note and pictures; a fact's "(source: ...)" is drawn small and grey.

Pictures are written to <site>/img as <page id>-NN.jpg (resized to the project's sizes when Pillow is there), so
no source file name reaches the site. Paths in pictures.json are relative to the project folder or absolute.

The output folder belongs to the build: every page is written again on every run, and pages and pictures the
outline no longer names are removed. A folder the build did not make is refused unless it is empty (--force
overrides). Links are relative and the home page is index.html, so the site opens by double-click and can be
served as it is from any static host.

Exit 0; 1 with --strict when a facts item or a picture is missing.
"""
import argparse
import html
import io
import json
import os
import re
import shutil
import sys

GENERATOR = "tools/wiki/build.py"
DEFAULTS = {
    "title": "Wiki",
    "subtitle": "",
    "intro": "",
    "footer": "",
    "as_of": "",
    "facts_heading": "What the project's files say",
    "status_words": {"BUILT": "Built", "PARTLY BUILT": "Partly built", "PLANNED": "Planned",
                     "IDEA ONLY": "Idea only", "NOTHING FOUND": "Not started"},
    "status_order": ["Built", "Partly built", "Planned", "Idea only", "Not started"],
    "status_class": {"Built": "s-built", "Partly built": "s-partly", "Planned": "s-planned",
                     "Idea only": "s-idea", "Not started": "s-none"},
    "status_labels": {},
    "meta_fields": [["next", "Next step"], ["ask", "Waiting on a decision"]],
    "priorities": ["Now", "Next", "Later", "Parked"],
    "tracker": True,
    "picture_note": "Click a picture for the full size.",
    "pictures": {"max_width": 1600, "thumb_width": 560, "quality": 86},
}
QUIET = ("Section", "Reference")


def read(p):
    with io.open(p, encoding="utf-8-sig") as f:
        return f.read()


def load_json(p, default=None):
    return json.loads(read(p)) if os.path.exists(p) else default


# ------------------------------------------------------------------------------------------------ facts

def load_facts(folder, words):
    """facts/<file>.md -> {(file, heading lowercased): {'status', 'body', 'title'}}"""
    out = {}
    if not os.path.isdir(folder):
        return out
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        parts = re.split(r"(?m)^## +", read(os.path.join(folder, name)))
        for part in parts[1:]:
            title, _, body = part.partition("\n")
            m = re.search(r"\*\*Status:\*\*\s*([A-Z][A-Z ]*[A-Z])", body)
            status = words.get(m.group(1).strip()) if m else None
            body = re.sub(r"(?m)^- \*\*Status:\*\*.*\n?", "", body, count=1)
            out[(name[:-3], title.strip().lower())] = {"status": status, "body": body.strip(), "title": title.strip()}
    return out


def find_facts(facts, ref):
    fname, _, item = ref.partition("#")
    key = item.strip().lower()
    hit = facts.get((fname, key))
    if hit is None:
        cands = [v for (fn, t), v in facts.items() if fn == fname and t.startswith(key)] or \
                [v for (fn, t), v in facts.items() if fn == fname and key in t]
        hit = cands[0] if cands else None
    return hit


# ------------------------------------------------------------------------------------------------ a small Markdown

def safe_href(url):
    return url if re.match(r"^(?:https?://|[\w./#-]+$)", url) and not url.lower().startswith("javascript") else "#"


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (safe_href(m.group(2)), m.group(1)), s)
    s = re.sub(r"\(source: ([^)]+)\)", r'<span class="src">(\1)</span>', s)
    return s


def md(text):
    """Headings (## to ####), lists (one nesting level), tables, paragraphs."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        m = re.match(r"^(#{2,4}) +(.*)", ln)
        if m:
            n = min(len(m.group(1)), 4)
            out.append("<h%d>%s</h%d>" % (n, inline(m.group(2)), n))
            i += 1
            continue
        if ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            rows = [r for r in rows if not all(re.match(r"^:?-+:?$", c) for c in r)]
            out.append("<table>")
            for k, r in enumerate(rows):
                tag = "th" if k == 0 else "td"
                out.append("<tr>" + "".join("<%s>%s</%s>" % (tag, inline(c), tag) for c in r) + "</tr>")
            out.append("</table>")
            continue
        if re.match(r"^\s*[-*] +", ln):
            out.append("<ul>")
            sub = False
            while i < len(lines) and re.match(r"^\s*[-*] +", lines[i]):
                indent = len(lines[i]) - len(lines[i].lstrip())
                item = re.sub(r"^\s*[-*] +", "", lines[i])
                i += 1
                while i < len(lines) and lines[i].strip() and not re.match(r"^\s*[-*] +", lines[i]) \
                        and not lines[i].startswith("#") and not lines[i].lstrip().startswith("|"):
                    item += " " + lines[i].strip()
                    i += 1
                if indent >= 2 and not sub:
                    out.append("<ul>")
                    sub = True
                if indent < 2 and sub:
                    out.append("</ul>")
                    sub = False
                out.append("<li>%s</li>" % inline(item))
            if sub:
                out.append("</ul>")
            out.append("</ul>")
            continue
        para = ln.strip()
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4} |\s*[-*] +|\s*\|)", lines[i]):
            para += " " + lines[i].strip()
            i += 1
        out.append("<p>%s</p>" % inline(para))
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ pictures

def build_pictures(project, site, plist, sizes, report):
    """pictures.json -> site/img/<page>-NN.jpg (and -t.jpg thumbs); returns {page: [rows]}."""
    try:
        from PIL import Image
    except ImportError:
        Image = None
        if plist:
            print("Pillow is not installed: pictures are copied as they are (no resizing, metadata kept)")
    img_dir = os.path.join(site, "img")
    os.makedirs(img_dir, exist_ok=True)
    built = {}
    for page, items in plist.items():
        rows = []
        for k, it in enumerate(items):
            src = it["path"] if os.path.isabs(it["path"]) else os.path.join(project, it["path"])
            if not os.path.isfile(src):
                report("missing picture for %s: %s" % (page, it["path"]))
                continue
            base = "%s-%02d" % (page, k + 1)
            if Image is not None:
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    if it.get("crop"):
                        im = im.crop(tuple(int(v) for v in it["crop"]))
                    full = sizes.get("wide_width", sizes["max_width"] * 2) if it.get("wide") else sizes["max_width"]
                    name = base + ".jpg"
                    save_fit(im, full, os.path.join(img_dir, name), sizes["quality"])
                    thumb = name
                    if sizes.get("thumb_width"):
                        thumb = base + "-t.jpg"
                        save_fit(im, sizes["thumb_width"] * (2 if it.get("wide") else 1),
                                 os.path.join(img_dir, thumb), sizes["quality"])
            else:
                if it.get("crop"):
                    report("picture for %s needs Pillow for its crop, copied whole: %s" % (page, it["path"]))
                name = base + os.path.splitext(src)[1].lower()
                shutil.copyfile(src, os.path.join(img_dir, name))
                thumb = name
            rows.append({"img": "img/" + name, "thumb": "img/" + thumb, "caption": it.get("caption", ""),
                         "where": it.get("where", ""), "group": it.get("group", ""), "wide": bool(it.get("wide"))})
        built[page] = rows
    return built


def save_fit(im, width, path, quality):
    """Save a copy no wider than `width`, keeping the shape."""
    from PIL import Image
    im = im.copy()
    if im.size[0] > width:
        im = im.resize((width, max(1, round(im.size[1] * width / im.size[0]))), Image.LANCZOS)
    im.save(path, "JPEG", quality=quality, optimize=True, progressive=True)


# ------------------------------------------------------------------------------------------------ the output folder

def claim(site, force):
    """The output folder must be empty, or one this build made (its index.html names the generator)."""
    if not os.path.isdir(site) or not os.listdir(site):
        os.makedirs(site, exist_ok=True)
        return
    idx = os.path.join(site, "index.html")
    ours = os.path.isfile(idx) and ('content="%s"' % GENERATOR) in read(idx)
    if not ours and not force:
        raise SystemExit("refusing: %s is not empty and was not made by this build (use --force)" % site)
    for name in os.listdir(site):
        p = os.path.join(site, name)
        if name.endswith(".html") and os.path.isfile(p) and ('content="%s"' % GENERATOR) in read(p):
            os.remove(p)
    shutil.rmtree(os.path.join(site, "img"), ignore_errors=True)


# ------------------------------------------------------------------------------------------------ the pages

CSS = """
:root{--bg:#f6f3ec;--ink:#1f1b16;--mut:#6b6358;--card:#fffdf8;--line:#ddd5c6;--acc:#7a3fb0;--gold:#8a6510}
@media (prefers-color-scheme:dark){:root{--bg:#17141a;--ink:#ece6da;--mut:#a59c8d;--card:#201c24;--line:#3a3340;--acc:#c79bf0;--gold:#e0b84e}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Georgia,'Times New Roman',serif}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.wrap{display:grid;grid-template-columns:280px minmax(0,1fr);min-height:100vh}
nav{border-right:1px solid var(--line);padding:18px 14px;position:sticky;top:0;height:100vh;overflow:auto;font:14px/1.4 'Segoe UI',Arial,sans-serif}
nav .name{font:700 17px 'Segoe UI',Arial,sans-serif;margin:0 0 4px;letter-spacing:.04em}nav .sub{color:var(--mut);margin:0 0 14px;font-size:12px}
nav ul{list-style:none;margin:0;padding-left:14px}nav>ul{padding-left:0}nav li{margin:3px 0}nav li.cur>a{font-weight:700;color:var(--ink)}
nav .top>a{font-weight:700;color:var(--gold);text-transform:uppercase;letter-spacing:.05em;font-size:12.5px}
main{padding:28px 44px 80px;max-width:1000px;min-width:0}
h1{font-size:30px;margin:.1em 0 .2em}h2{font-size:21px;margin:1.5em 0 .4em;border-bottom:1px solid var(--line);padding-bottom:4px}
h3{font-size:17px;margin:1.3em 0 .3em}h4{font-size:15px;margin:1em 0 .2em}
.crumb{font:13px 'Segoe UI',Arial,sans-serif;color:var(--mut)}
.badge{display:inline-block;font:600 11.5px 'Segoe UI',Arial,sans-serif;padding:2px 9px;border-radius:99px;border:1px solid var(--line);margin-right:6px;white-space:nowrap}
.s-built{background:#2e7d4f;color:#fff;border-color:#2e7d4f}.s-partly{background:#8a6510;color:#fff;border-color:#8a6510}
.s-planned{background:#3d6fb5;color:#fff;border-color:#3d6fb5}.s-idea{background:#7a5fa0;color:#fff;border-color:#7a5fa0}
.s-none{background:transparent;color:var(--mut)}.s-section{background:transparent;color:var(--mut);border-style:dashed}
.p-0{background:#b03a3a;color:#fff;border-color:#b03a3a}.p-1{background:#b5641f;color:#fff;border-color:#b5641f}.p-n{color:var(--mut)}
.meta{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:14px 0 6px;font:14.5px/1.5 'Segoe UI',Arial,sans-serif}
.meta p{margin:.35em 0}.meta b{font-weight:600}
table{border-collapse:collapse;width:100%;margin:10px 0;font:14px/1.4 'Segoe UI',Arial,sans-serif;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}th{background:var(--card)}
li{margin:.25em 0}code{font:13px Consolas,monospace;background:var(--card);padding:1px 4px;border-radius:4px}
.src{color:var(--mut);font:12px 'Segoe UI',Arial,sans-serif}
.kids{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;margin:12px 0}
.kid{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font:14px/1.4 'Segoe UI',Arial,sans-serif}
.kid a{font-weight:600;font-size:15px}.kid p{margin:.4em 0 0;color:var(--mut)}
.kidpic{display:block;width:100%;height:150px;object-fit:cover;border-radius:8px;margin:0 0 8px}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px;margin:14px 0 4px}
.gal figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.gal figure.wide{grid-column:1/-1}.gal img{display:block;width:100%;height:auto}
.gal figcaption{padding:7px 10px 9px;font:13.5px/1.4 'Segoe UI',Arial,sans-serif;color:var(--mut)}
.foot{margin-top:50px;color:var(--mut);font:12.5px/1.5 'Segoe UI',Arial,sans-serif;border-top:1px solid var(--line);padding-top:10px}
@media (max-width:820px){.wrap{grid-template-columns:1fr}nav{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}main{padding:18px 16px}}
"""


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Build a static wiki from an outline, fact files, notes and pictures.")
    ap.add_argument("--project", required=True, help="the project folder (wiki.json, outline.json, facts/, notes/)")
    ap.add_argument("--out", help="the site folder (default: <project>/site)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when a facts item or a picture is missing")
    ap.add_argument("--force", action="store_true", help="write into a non-empty folder this build did not make")
    a = ap.parse_args(argv)

    here = os.path.dirname(os.path.abspath(__file__))
    project = a.project if os.path.isdir(a.project) else os.path.join(here, a.project)
    project = os.path.abspath(project)
    if not os.path.isfile(os.path.join(project, "outline.json")):
        raise SystemExit("no outline.json in %s" % project)
    cfg = dict(DEFAULTS)
    cfg.update(load_json(os.path.join(project, "wiki.json"), {}))
    sizes = dict(DEFAULTS["pictures"])
    sizes.update(cfg.get("pictures") or {})
    site = os.path.abspath(a.out or os.path.join(project, "site"))
    outline = load_json(os.path.join(project, "outline.json"))
    facts = load_facts(os.path.join(project, "facts"), cfg["status_words"])
    problems = []
    claim(site, a.force)
    pics = build_pictures(project, site, load_json(os.path.join(project, "pictures.json"), {}), sizes,
                          problems.append)

    pages = outline["pages"]
    nodes = {n["id"]: n for n in pages}
    kids, rkids = {}, {}
    for n in pages:
        if n.get("parent") and n["parent"] not in nodes:
            raise SystemExit("page %s names a parent that is not in the outline: %s" % (n["id"], n["parent"]))
        kids.setdefault(n.get("parent"), []).append(n["id"])
        if not n.get("detail"):
            rkids.setdefault(n.get("parent"), []).append(n["id"])
    for n in pages:
        f = find_facts(facts, n["facts"]) if n.get("facts") else None
        if n.get("facts") and f is None:
            problems.append("missing facts for %s: %s" % (n["id"], n["facts"]))
        n["_f"] = f
        n["status"] = n.get("status") or (f["status"] if f and f["status"] else
                                          ("Section" if rkids.get(n["id"]) else "Not started"))
        note = os.path.join(project, "notes", n["id"] + ".md")
        n["_note"] = read(note) if os.path.exists(note) else ""

    prio = cfg.get("priorities") or []
    label = cfg.get("status_labels") or {}

    def badge(status):
        return '<span class="badge %s">%s</span>' % (cfg["status_class"].get(status, "s-none"),
                                                    html.escape(label.get(status, status)))

    def prio_badge(p):
        k = prio.index(p) if p in prio else -1
        return '<span class="badge %s">%s</span>' % ("p-%d" % k if k in (0, 1) else "p-n", html.escape(p))

    def trail(nid):
        t = []
        while nid:
            t.append(nid)
            nid = nodes[nid].get("parent")
        return t[::-1]

    def rollup(nid):
        ks = rkids.get(nid)
        if not ks:
            return [nodes[nid]["status"]]
        r = []
        for k in ks:
            r += rollup(k)
        return r

    def roll_text(nid):
        r = [s for s in rollup(nid) if s not in QUIET]
        return ", ".join("%d %s" % (r.count(s), label.get(s, s).lower()) for s in cfg["status_order"] if r.count(s))

    def nav(cur):
        path = set(trail(cur)) if cur in nodes else set()

        def ul(parent, depth):
            s = "<ul>"
            for k in kids.get(parent, []):
                cls = ("top " if depth == 0 else "") + ("cur" if k == cur else "")
                s += '<li class="%s"><a href="%s.html">%s</a>' % (cls.strip(), k, html.escape(nodes[k]["title"]))
                if kids.get(k) and (depth == 0 or k in path):
                    s += ul(k, depth + 1)
                s += "</li>"
            return s + "</ul>"
        extra = '<li class="top %s"><a href="tracker.html">Tracker</a></li>' % ("cur" if cur == "tracker" else "") \
            if cfg.get("tracker") else ""
        return ('<nav><p class="name"><a href="index.html">%s</a></p><p class="sub">%s</p>'
                '<ul><li class="top %s"><a href="index.html">Home</a></li>%s</ul>%s</nav>'
                % (html.escape(cfg["title"]), html.escape(cfg["subtitle"]), "cur" if cur == "index" else "", extra,
                   ul(None, 0)))

    foot = inline(cfg["footer"]) + ((" Built %s." % html.escape(cfg["as_of"])) if cfg.get("as_of") else "")

    def page(fid, title, body, cur):
        doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
               '<meta name="viewport" content="width=device-width,initial-scale=1">'
               '<meta name="generator" content="%s"><title>%s · %s</title><style>%s</style></head><body>'
               '<div class="wrap">%s<main>%s<div class="foot">%s</div></main></div></body></html>\n'
               % (GENERATOR, html.escape(title), html.escape(cfg["title"]), CSS, nav(cur), body, foot))
        with io.open(os.path.join(site, fid + ".html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(doc)

    def first_pic(nid):
        if pics.get(nid):
            return pics[nid][0]
        for g in kids.get(nid, []):
            p = first_pic(g)
            if p:
                return p
        return None

    def cards(ids, with_pics):
        b = '<div class="kids">'
        for k in ids:
            c = nodes[k]
            kp = first_pic(k) if with_pics else None
            thumb = ('<a href="%s.html"><img class="kidpic" loading="lazy" src="%s" alt=""></a>' % (k, kp["thumb"])
                     if kp else "")
            tag = ('<span class="src">%s</span>' % roll_text(k)) if rkids.get(k) else \
                ("" if c["status"] in QUIET else badge(c["status"]))
            b += '<div class="kid">%s<a href="%s.html">%s</a><br>%s<p>%s</p></div>' % (
                thumb, k, html.escape(c["title"]), tag, inline(c.get("summary", "")[:200]))
        return b + "</div>"

    for n in pages:
        t = trail(n["id"])
        crumb = " / ".join(['<a href="index.html">Home</a>'] +
                           ['<a href="%s.html">%s</a>' % (x, html.escape(nodes[x]["title"])) for x in t[:-1]])
        tags = "" if n["status"] in QUIET else badge(n["status"]) + (prio_badge(n["priority"]) if prio and
                                                                       n.get("priority") else "")
        b = '<div class="crumb">%s</div><h1>%s</h1><div>%s</div>' % (crumb, html.escape(n["title"]), tags)
        meta = "<p>%s</p>" % inline(n["summary"]) if n.get("summary") else ""
        if rkids.get(n["id"]):
            meta += "<p><b>Under this heading:</b> %s.</p>" % roll_text(n["id"])
        for key, words in cfg.get("meta_fields") or []:
            if n.get(key):
                meta += "<p><b>%s:</b> %s</p>" % (html.escape(words), inline(n[key]))
        if meta:
            b += '<div class="meta">%s</div>' % meta
        if kids.get(n["id"]):
            b += cards(kids[n["id"]], True)
        if n["_note"]:
            b += md(n["_note"])
        rows = pics.get(n["id"], [])
        if rows:
            b += "<h2>Pictures</h2>"
            group = None
            for r in rows:
                if r["group"] != group:
                    if group is not None:
                        b += "</div>"
                    group = r["group"]
                    if group:
                        b += "<h3>%s</h3>" % html.escape(group)
                    b += '<div class="gal">'
                cap = html.escape(r["caption"]) + ((' <span class="src">(%s)</span>' % html.escape(r["where"]))
                                                   if r["where"] else "")
                b += ('<figure%s><a href="%s"><img loading="lazy" src="%s" alt="%s"></a><figcaption>%s</figcaption>'
                      '</figure>' % (' class="wide"' if r["wide"] else "", r["img"], r["thumb"],
                                     html.escape(r["caption"], quote=True), cap))
            b += '</div><p class="src">%s</p>' % inline(cfg["picture_note"])
        if n["_f"]:
            b += "<h2>%s</h2>%s" % (html.escape(cfg["facts_heading"]), md(n["_f"]["body"]))
        page(n["id"], n["title"], b, n["id"])

    if cfg.get("tracker"):
        leaves = [n for n in pages if not rkids.get(n["id"]) and not n.get("detail") and n["status"] not in QUIET]
        b = "<h1>Tracker</h1><p>Every page in one table: where it stands, how soon it is planned, and what is next.</p>"
        b += "<p>" + " ".join("%s %d" % (badge(s), sum(1 for n in leaves if n["status"] == s))
                              for s in cfg["status_order"] if any(n["status"] == s for n in leaves)) + "</p>"
        groups = (prio + ["Not set"]) if prio else ["All"]
        fields = cfg.get("meta_fields") or []
        for g in groups:
            rows = [n for n in leaves if (n.get("priority") or "Not set") == g or g == "All"]
            if not rows:
                continue
            b += "<h2>%s</h2><table><tr><th>Page</th><th>Status</th>%s</tr>" % (
                html.escape(g if g == "All" else "Priority: " + g), "".join("<th>%s</th>" % html.escape(w)
                                                                            for _, w in fields))
            order = cfg["status_order"]
            for n in sorted(rows, key=lambda n: (order.index(n["status"]) if n["status"] in order else 99,
                                                 n["title"])):
                where = " / ".join(nodes[x]["title"] for x in trail(n["id"])[:-1])
                b += '<tr><td><a href="%s.html">%s</a><br><span class="src">%s</span></td><td>%s</td>%s</tr>' % (
                    n["id"], html.escape(n["title"]), html.escape(where), badge(n["status"]),
                    "".join("<td>%s</td>" % inline(n.get(k, "")) for k, _ in fields))
            b += "</table>"
        page("tracker", "Tracker", b, "tracker")

    b = "<h1>%s</h1>" % html.escape(cfg["title"]) + ("<p>%s</p>" % inline(cfg["intro"]) if cfg["intro"] else "")
    home = os.path.join(project, "notes", "index.md")
    if os.path.exists(home):
        b += md(read(home))
    b += cards(kids.get(None, []), True)
    page("index", cfg["title"], b, "index")

    npics = sum(len(v) for v in pics.values())
    for p in problems:
        print(p)
    print("pages %d, facts items %d, pictures %d, problems %d -> %s"
          % (len(pages) + 1 + (1 if cfg.get("tracker") else 0), len(facts), npics, len(problems), site))
    return 1 if (a.strict and problems) else 0


if __name__ == "__main__":
    sys.exit(main())
