#!/usr/bin/env python3
r"""import_facts.py: copy the researchers' fact files into a wiki project, with the project's wording rules applied.

Needs:  Python 3.8+, standard library only.
Fits:   between a research pass and the build: the researchers write where they like; only what passes the
        wording rules reaches the wiki's facts/ folder.
Taken:  6 Dec 2026, from the developers' own wiki.

    python import_facts.py --project example --from example/research [--dry-run]

Every facts-*.md in --from is read, the project's wording.json rules are applied in order (each a regex and its
replacement), and the result is written to <project>/facts/ under the same name. Then every pattern in the rules'
"must_not_survive" list is searched for in the result: a file where one still matches is NOT written, its matches
are printed, and the exit is 1, so a chain stops before the build.

Why a step of its own: the sources a researcher reads (code names, data keys, the team's shorthand) carry words
the wiki must not, and asking every researcher to rewrite as they go fails one item in fifty. A rule applied on
the way in never forgets, and the must-not-survive list proves it held.

wording.json:
    {"rules": [["<regex>", "<replacement>"], ...], "must_not_survive": ["<regex>", ...]}
"""
import argparse
import io
import json
import os
import re
import sys


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Copy fact files into a wiki project through its wording rules.")
    ap.add_argument("--project", required=True, help="the wiki project folder (its wording.json is used)")
    ap.add_argument("--from", dest="src", required=True, help="the folder the researchers wrote facts-*.md into")
    ap.add_argument("--dry-run", action="store_true", help="report, write nothing")
    a = ap.parse_args(argv)

    here = os.path.dirname(os.path.abspath(__file__))
    project = a.project if os.path.isdir(a.project) else os.path.join(here, a.project)
    src = a.src if os.path.isdir(a.src) else os.path.join(here, a.src)
    wpath = os.path.join(project, "wording.json")
    rules = {"rules": [], "must_not_survive": []}
    if os.path.isfile(wpath):
        with io.open(wpath, encoding="utf-8-sig") as f:
            rules.update(json.load(f))
    compiled = [(re.compile(p), r) for p, r in rules["rules"]]
    guards = [re.compile(p) for p in rules["must_not_survive"]]
    dst = os.path.join(project, "facts")
    names = sorted(n for n in os.listdir(src) if n.startswith("facts-") and n.endswith(".md"))
    if not names:
        raise SystemExit("no facts-*.md in %s" % src)
    bad = 0
    for name in names:
        with io.open(os.path.join(src, name), encoding="utf-8-sig") as f:
            text = f.read()
        changes = 0
        for rx, rep in compiled:
            text, k = rx.subn(rep, text)
            changes += k
        left = sorted({m.group(0) for g in guards for m in g.finditer(text)})
        if left:
            bad += 1
            print("%s: %d changes; NOT written, still holds %s" % (name, changes, ", ".join(repr(x) for x in left[:8])))
            continue
        if not a.dry_run:
            os.makedirs(dst, exist_ok=True)
            with io.open(os.path.join(dst, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        print("%s: %d changes, %s" % (name, changes, "would be written" if a.dry_run else "written"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
