#!/usr/bin/env python3
"""sheets.py: frame sheets of a film, so every scene, cut and word can be looked at as still frames, labelled.

Needs:  Python 3.8+, standard library only; ffmpeg and ffprobe on PATH (filmlib.py beside this file).
Fits:   after every cut, before anyone is asked to watch it: the checks are done on frames, not by playing the film.
Taken:  6 Dec 2026.

    python sheets.py FILM --out DIR [--chapters CH.json]           each scene's first, middle and last frame, and the
                                                                    frames either side of every cut inside it
    python sheets.py FILM --out DIR --chapters CH.json --scene N   every frame of scene N (--step K: every K-th)
    python sheets.py FILM --out DIR --every 2.0                    one frame every 2 s of the whole film
              [--cols 4] [--thumb 400] [--per 16]

Each picture on a sheet is labelled with its scene, what it is (in, mid, out, before or after a cut), its frame number
and its time, so a fault seen on a sheet can be found in the film at once. A film's frames are counted the way the
decoder delivers them (frame 0 first), which is the frame numbering cut.py's chapters use. Sheets are JPEGs named
sheet-01.jpg, sheet-02.jpg ... in DIR; the list of what is on each is printed and written to DIR/sheets.txt.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import filmlib as F  # noqa: E402


def wanted(a, info):
    """[(frame, label)] in film order."""
    fps = info["fps"] or 30.0
    out = {}
    if a.chapters:
        with open(a.chapters, encoding="utf-8") as f:
            ch = json.load(f)["chapters"]
        for c in ch:
            f0, f1 = c["frames"]
            if a.scene is not None:
                if str(c["n"]) != str(a.scene):
                    continue
                for j in range(f0, f1 + 1, max(1, a.step)):
                    out[j] = "%s  f%d" % (c["n"], j - f0)
                continue
            out.setdefault(f0, "%s in" % c["n"])
            out.setdefault((f0 + f1) // 2, "%s mid" % c["n"])
            out.setdefault(f1, "%s out" % c["n"])
            for k, s in enumerate(c.get("shots", [])[1:], 2):
                a0 = s["frames"][0]
                out[a0 - 1] = "%s cut %d before" % (c["n"], k - 1)
                out[a0] = "%s cut %d after" % (c["n"], k - 1)
        if a.scene is not None and not out:
            raise SystemExit("no scene %s in %s" % (a.scene, a.chapters))
    else:
        step = max(1, int(round(a.every * fps)))
        for j in range(0, info["frames"], step):
            out[j] = "every %.1f s" % a.every
    return sorted(out.items()), fps


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Labelled frame sheets of a film.")
    ap.add_argument("film")
    ap.add_argument("--out", required=True, help="the folder for the sheets")
    ap.add_argument("--chapters", help="the film's chapters JSON (cut.py): scenes and cuts")
    ap.add_argument("--scene", help="with --chapters: every frame of this scene")
    ap.add_argument("--step", type=int, default=1, help="with --scene: every K-th frame (default 1)")
    ap.add_argument("--every", type=float, default=2.0, help="without --chapters: one frame every S seconds (default 2)")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--thumb", type=int, default=400, help="width of each picture, px (default 400)")
    ap.add_argument("--per", type=int, default=16, help="pictures a sheet (default 16)")
    a = ap.parse_args(argv)
    info = F.probe(a.film)
    rows, fps = wanted(a, info)
    rows = [(j, l) for j, l in rows if 0 <= j < info["frames"]]
    tw = a.thumb
    th = int(round(tw * info["height"] / float(info["width"]) / 2)) * 2
    band = 24
    frames = F.frames_at(a.film, [j for j, _ in rows], tw, th)
    os.makedirs(a.out, exist_ok=True)
    listing = []
    for s, k in enumerate(range(0, len(rows), a.per), 1):
        chunk = rows[k:k + a.per]
        cols = min(a.cols, len(chunk))
        nrow = (len(chunk) + cols - 1) // cols
        gap = 6
        cw, chh = cols * (tw + gap) + gap, nrow * (th + band + gap) + gap
        cv = F.canvas(cw, chh)
        for i, (j, lab) in enumerate(chunk):
            x = gap + (i % cols) * (tw + gap)
            y = gap + (i // cols) * (th + band + gap)
            fr = frames.get(j)
            if fr and len(fr) == tw * th * 3:
                F.paste(cv, cw, x, y, fr, tw, th)
            else:
                F.fill(cv, cw, x, y, tw, th, (90, 20, 20))
            F.fill(cv, cw, x, y + th, tw, band, (8, 8, 10))
            text = "%s %d %s" % (lab, j, F.clock(j / fps))
            fit = max(4, (tw - 8) // 12)                 # the font at scale 2 is 12 px a character
            if len(text) > fit:
                text = "%s %d %s" % (lab[:max(1, fit - len(" %d %s" % (j, F.clock(j / fps))))], j, F.clock(j / fps))
            F.draw_text(cv, cw, chh, x + 4, y + th + 6, text[:fit], scale=2)
        path = os.path.join(a.out, "sheet-%02d.jpg" % s)
        F.write_image(cv, cw, chh, path, quality=3)
        line = "%s: %s" % (os.path.basename(path), "; ".join("%s (frame %d)" % (l, j) for j, l in chunk))
        listing.append(line)
        print(line)
    with open(os.path.join(a.out, "sheets.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(listing) + "\n")
    print("%d frames on %d sheets in %s" % (len(rows), len(listing), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
