#!/usr/bin/env python3
"""review_page.py: one HTML page to review a cut: the film, a scene list that seeks, and the faults named, not hidden.

Needs:  Python 3.8+, standard library only.
Fits:   the last step of every cut: the person who decides watches here, jumps to any scene, and reads what is wrong.
Taken:  6 Dec 2026.

    python review_page.py CHAPTERS.json --out index.html [--film FILM] [--notes NOTES.json] [--map BED-MAP.json]
                                                          [--sheet IMG ...] [--title "..."]

From cut.py's chapters it lists every scene (its time, number, place and words) as a button that moves the film to
that scene; the scene playing is lit as the film runs. From a notes file (all of it optional):

    {"lead": "one paragraph: what this cut is",
     "faults": [{"scene": 3, "at": 12.4, "what": "what is wrong, where to look"}],
     "changed": [{"scene": 2, "what": "what you see now", "why": "why"}],
     "decide": ["a question only the reviewer can answer, with its options"]}

every known fault is listed with a button to its moment (a fault is never left for the reviewer to find), and with
--map the music's joins are listed with what an ear should check at each. --sheet adds frame sheets at the foot.
Every link is relative to the page, so the page and its film can be copied anywhere together, or served as they are.
"""
import argparse
import html
import json
import os
import sys

E = html.escape

CSS = """
:root{--bg:#f6f3ec;--card:#fffdf8;--ink:#1f1b16;--dim:#6b6358;--acc:#7a3fb0;--line:#ddd5c6;--warn:#a3341f}
@media (prefers-color-scheme:dark){:root{--bg:#15121a;--card:#201b28;--ink:#efe6d6;--dim:#a99fb0;--acc:#c79bf0;
--line:#352d42;--warn:#f08a6a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Georgia,serif}
main{max-width:1180px;margin:0 auto;padding:24px 16px 80px}
h1{font:700 30px/1.2 system-ui,sans-serif;margin:0 0 8px}h2{font:700 20px/1.3 system-ui,sans-serif;margin:36px 0 10px;
border-top:1px solid var(--line);padding-top:18px}p{max-width:78ch}.dim{color:var(--dim)}
video{width:100%;background:#000;border-radius:8px;display:block}
.grid{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:20px;align-items:start}
.side{max-height:72vh;overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:6px}
ol{list-style:none;margin:0;padding:0}button.s{all:unset;cursor:pointer;display:grid;grid-template-columns:58px 30px 1fr;
gap:2px 8px;width:100%;padding:6px;border-radius:6px;font:14px/1.3 system-ui,sans-serif}
button.s:hover,button.s.on{background:color-mix(in srgb,var(--acc) 18%,transparent)}
.t{color:var(--acc);font-variant-numeric:tabular-nums}.n{color:var(--dim)}.w{grid-column:3;color:var(--dim);font-size:13px}
table{border-collapse:collapse;width:100%;font:14.5px/1.45 system-ui,sans-serif}th,td{text-align:left;vertical-align:top;
border-bottom:1px solid var(--line);padding:7px 10px 7px 0}th{color:var(--dim);font-weight:600}
button.go{font:13px system-ui,sans-serif;cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--acc);
border-radius:5px;padding:2px 8px}.fault{color:var(--warn);font-weight:600}img.sheet{width:100%;border-radius:8px;margin:8px 0}
@media(max-width:860px){.grid{grid-template-columns:1fr}.side{max-height:none}}
"""

JS = """
const v=document.getElementById('v');const ss=[...document.querySelectorAll('button.s')];
document.querySelectorAll('button[data-t]').forEach(b=>b.addEventListener('click',()=>{
  v.currentTime=parseFloat(b.dataset.t)+0.02;v.play();}));
v.addEventListener('timeupdate',()=>{let on=null;ss.forEach(b=>{if(parseFloat(b.dataset.t)<=v.currentTime+0.05)on=b;});
  ss.forEach(b=>b.classList.toggle('on',b===on));});
"""


def mmss(t):
    return "%d:%04.1f" % (int(t // 60), t - 60 * int(t // 60))


def relto(path, page_dir):
    return os.path.relpath(os.path.abspath(path), page_dir).replace(os.sep, "/")


def main(argv=None):
    ap = argparse.ArgumentParser(description="A review page for a cut: the film, a scene list that seeks, the faults.")
    ap.add_argument("chapters", help="the cut's chapters JSON (cut.py)")
    ap.add_argument("--out", required=True, help="the page to write")
    ap.add_argument("--film", help="the film (default: the chapters' own, beside them)")
    ap.add_argument("--notes", help="a notes JSON: lead, faults, changed, decide")
    ap.add_argument("--map", help="the bed's map (joins.py), to list the joins and what to listen for")
    ap.add_argument("--sheet", action="append", default=[], help="a frame sheet to show at the foot (repeatable)")
    ap.add_argument("--title", help="the page's title (default: the chapters' title)")
    a = ap.parse_args(argv)
    with open(a.chapters, encoding="utf-8") as f:
        C = json.load(f)
    N = {}
    if a.notes:
        with open(a.notes, encoding="utf-8") as f:
            N = json.load(f)
    page_dir = os.path.dirname(os.path.abspath(a.out))
    film = a.film or os.path.join(os.path.dirname(os.path.abspath(a.chapters)), C["film"])
    title = a.title or C.get("title") or "A cut for review"
    starts = {str(c["n"]): c["start"] for c in C["chapters"]}

    scenes = []
    for c in C["chapters"]:
        words = " · ".join(w for w in c.get("words", []) if w)
        scenes.append('<li><button class="s" data-t="%.3f"><span class="t">%s</span><span class="n">%s</span>'
                      '<span>%s</span><span class="w">%s</span></button></li>'
                      % (c["start"], mmss(c["start"]), E(str(c["n"])), E(c.get("place", "")), E(words)))
    body = ['<h1>%s</h1>' % E(title)]
    if N.get("lead"):
        body.append("<p>%s</p>" % E(N["lead"]))
    body.append('<p class="dim">%d scenes, %s, %d frames at %s fps. Press a scene to go to it.</p>'
                % (len(C["chapters"]), mmss(C.get("total_s", 0)), C.get("frames", 0), C.get("fps", "")))
    body.append('<div class="grid"><div><video id="v" src="%s" controls preload="metadata"></video></div>'
                '<div class="side"><ol>%s</ol></div></div>' % (E(relto(film, page_dir)), "".join(scenes)))

    faults = N.get("faults", [])
    body.append("<h2>Known faults in this cut</h2>")
    if faults:
        rows = []
        for x in faults:
            t = x.get("at", starts.get(str(x.get("scene")), 0))
            rows.append('<tr><td><button class="go" data-t="%.3f">%s</button></td><td>%s</td><td class="fault">%s</td></tr>'
                        % (t, mmss(t), E(str(x.get("scene", ""))), E(x["what"])))
        body.append("<table><tr><th>When</th><th>Scene</th><th>What is wrong</th></tr>%s</table>" % "".join(rows))
    else:
        body.append('<p class="dim">None listed. If you see one, it was missed: say so.</p>')
    if N.get("changed"):
        body.append("<h2>What changed since the last cut</h2><table><tr><th>Scene</th><th>What you see now</th><th>Why</th></tr>")
        for x in N["changed"]:
            t = starts.get(str(x.get("scene")), 0)
            body.append('<tr><td><button class="go" data-t="%.3f">%s</button></td><td>%s</td><td>%s</td></tr>'
                        % (t, E(str(x.get("scene", ""))), E(x.get("what", "")), E(x.get("why", ""))))
        body.append("</table>")
    if a.map:
        with open(a.map, encoding="utf-8") as f:
            M = json.load(f)
        body.append("<h2>The music: where it is joined, and what to listen for</h2>")
        rows = []
        for j in M.get("joins", []):
            t = j.get("film", 0)
            notes = "; ".join(j.get("listen_for", [])) or "nothing flagged: listen anyway"
            rows.append('<tr><td><button class="go" data-t="%.3f">%s</button></td><td>%d into %d</td><td>%.3f</td><td>%s</td></tr>'
                        % (max(0, t - 2), mmss(t), j["out_of"], j["into"], j["score"], E(notes)))
        body.append("<table><tr><th>Join</th><th>Bars</th><th>Score</th><th>Listen for</th></tr>%s</table>" % "".join(rows)
                    if rows else '<p class="dim">The record runs unbroken: no join.</p>')
        for k, v in (M.get("lines_heard_twice") or {}).items():
            body.append('<p class="fault">A sung line is heard more than once: %s (bars %s).</p>' % (E(k), E(", ".join(map(str, v)))))
        body.append('<p class="dim">The buttons start two seconds before each join.</p>')
    if N.get("decide"):
        body.append("<h2>For you to decide</h2><ol style=\"list-style:decimal;padding-left:22px\">%s</ol>"
                    % "".join("<li>%s</li>" % E(d) for d in N["decide"]))
    for s in a.sheet:
        body.append('<h2>Frames</h2><img class="sheet" src="%s" alt="frame sheet">' % E(relto(s, page_dir)))
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
           'initial-scale=1"><title>%s</title><style>%s</style></head><body><main>%s</main><script>%s</script></body></html>'
           % (E(title), CSS, "\n".join(body), JS))
    os.makedirs(page_dir, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(doc)
    print("wrote %s: %d scenes, %d faults named%s" % (a.out, len(C["chapters"]), len(faults), ", joins listed" if a.map else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
