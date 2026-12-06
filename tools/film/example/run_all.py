#!/usr/bin/env python3
"""run_all.py: the whole example chain in one command: takes and record, beats, joins and bed, cut, sheets, review page.

Needs:  Python 3.8+ and numpy (for beats.py and joins.py); ffmpeg and ffprobe on PATH.
Fits:   to see the film tools work end to end on a fresh checkout, with nothing from any real film.
Taken:  6 Dec 2026.

    python run_all.py            writes media/ and work/ beside this file (both are made here; delete them freely)

The steps, each a command you can run yourself (they are printed as they run):
  1. make_example.py                      three test-pattern takes, a 64 s record, its lyric track
  2. beats.py media/record.mka --srt auto the record's tempo, bars, sections and sung lines
  3. joins.py --into 24, then --program   the best joins into bar 24; the bed of bars 0-7 and 24-31, and its map
  4. cut.py shots.json --dry-run, then    the plan; the film work/film-v1.mp4; then the same again, which is refused
  5. sheets.py                            work/sheets-v1/: every scene's in, middle and out, both sides of every cut
  6. review_page.py                       work/index.html: the film, the scenes that seek, the faults, the join
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
PY = [sys.executable, "-I"]


def step(args, expect=0):
    shown = " ".join(os.path.relpath(a, HERE) if os.path.isabs(a) and a.startswith(TOOLS) else a for a in args[2:])
    print("\n$ python %s" % shown, flush=True)
    rc = subprocess.call(args, cwd=HERE)
    if rc != expect:
        raise SystemExit("step failed (exit %d, expected %d)" % (rc, expect))


def main():
    media, work = os.path.join(HERE, "media"), os.path.join(HERE, "work")
    os.makedirs(work, exist_ok=True)
    t = lambda name: os.path.join(TOOLS, name)  # noqa: E731
    step(PY + [os.path.join(HERE, "make_example.py"), "--out", media])
    step(PY + [t("beats.py"), os.path.join(media, "record.mka"), "--near", "120", "--srt", "auto",
               "--out", os.path.join(work, "beats.json")])
    step(PY + [t("joins.py"), os.path.join(work, "beats.json"), "--into", "24", "--top", "5"])
    step(PY + [t("joins.py"), os.path.join(work, "beats.json"), "--program", "0-9,18-21,26-31"])
    step(PY + [t("joins.py"), os.path.join(work, "beats.json"), "--program", "0-7,24-31", "--record",
               os.path.join(media, "record.wav"), "--out", os.path.join(work, "bed.wav"), "--map",
               os.path.join(work, "bed-map.json"), "--fade-out", "1.0"])
    film = os.path.join(work, "film-v1.mp4")
    for p in (film, os.path.join(work, "film-v1-chapters.json"), os.path.join(work, "film-v1-cut-log.txt")):
        if os.path.exists(p):                      # this script remakes its own example; a real cut is never removed
            os.remove(p)
    step(PY + [t("cut.py"), os.path.join(HERE, "shots.json"), "--out", film, "--dry-run"])
    step(PY + [t("cut.py"), os.path.join(HERE, "shots.json"), "--out", film])
    print("\n(the same cut again, to the same name: it must be refused)")
    step(PY + [t("cut.py"), os.path.join(HERE, "shots.json"), "--out", film], expect=2)
    step(PY + [t("sheets.py"), film, "--chapters", os.path.join(work, "film-v1-chapters.json"), "--out",
               os.path.join(work, "sheets-v1"), "--thumb", "320"])
    step(PY + [t("review_page.py"), os.path.join(work, "film-v1-chapters.json"), "--out", os.path.join(work, "index.html"),
               "--notes", os.path.join(HERE, "notes.json"), "--map", os.path.join(work, "bed-map.json"),
               "--sheet", os.path.join(work, "sheets-v1", "sheet-01.jpg")])
    print("\ndone: open work/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
