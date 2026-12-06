#!/usr/bin/env python3
"""cut.py: build a film from a shot list held as data: named takes, their windows, words on the beats, one music bed.

Needs:  Python 3.8+, standard library only; ffmpeg and ffprobe on PATH (filmlib.py beside this file).
Fits:   after joins.py has built the bed and its map: one command makes the whole cut, every time, from the JSON alone.
Taken:  6 Dec 2026.

    python cut.py SHOTS.json --out film-v1.mp4 [--dry-run]

The shot list (paths in it are relative to the shot list's own folder; see example/shots.json):

    {"title": "...", "size": [1280, 720], "fps": 30,
     "takes": "media",                       the folder the takes are in
     "music": "work/bed.wav",                the bed (optional: no bed, no sound)
     "map": "work/bed-map.json",             the bed's map from joins.py (optional: then only seconds and frames)
     "scenes": [
       {"n": 1, "place": "where and when", "until": "bar:2",
        "shots": [{"take": "clip-a.mp4", "in": 1.0},
                  {"take": "clip-b.mp4", "in": 0.0, "from": "beat:5", "crop": [x, y, w, h]}],
        "supers": [{"text": "WORDS.", "from": "line:0", "to": "bar:2", "where": "lower-left", "scale": 4}],
        "stamp": "in development"}]}

A scene runs from the last scene's "until" (the first from 0) to its own. Its first shot starts with it; every later
shot names where its cut falls ("from"). A time is "bar:N", "beat:N" or "line:N" (bars, beats and sung lines of the
bed's map, in film order, from 0), "bar:N+K" (K beats after bar N's downbeat), "line:N.end", "end" (the bed's end),
"frame:N", or seconds.
Every time becomes a whole frame (rounded), so cuts and words land on the frame the music says.

The rules it keeps, because each one cost a cut once:
  * only named takes are read. A take in the folder that the list does not name is listed as unused, never picked up;
  * a take must hold the frames its window needs after its in-point, or the cut stops before anything is written;
  * every cut is reported against the nearest beat of the map (in ms), and a cut more than half a frame from one is
    marked OFF BEAT, so a cut that misses its beat is seen in the log, not heard in the review;
  * a new cut goes under a new name: if the film, its chapters or its log already exist, nothing is written. A cut
    someone has seen is never written over, so "the cut you saw" always still exists;
  * "stamp" puts a small boxed tag on the whole scene: an unfinished feature is shown and labelled, never hidden.

Words are drawn in filmlib's pixel font. To bring your own lettering, give a super "png": "file.png" (an RGBA picture
made with any tool) instead of "text"; it is placed by "where" the same way.

Writes the film (H.264 crf 18, yuv420p, AAC 192k, faststart), <film>-chapters.json (every scene: its frames, place,
words, shots with their take, in-point and beat) and <film>-cut-log.txt. --dry-run prints the plan and writes nothing.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import filmlib as F  # noqa: E402

TAKE_EXT = (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v")


class Clock:
    def __init__(self, fps, M):
        self.fps, self.M = fps, M or {}

    def sec(self, ref, what):
        if isinstance(ref, (int, float)):
            return float(ref)
        s = str(ref).strip()
        if re.fullmatch(r"-?\d+(\.\d+)?", s):
            return float(s)
        if s == "end":
            if not self.M.get("total"):
                raise SystemExit("%s: 'end' needs the bed's map" % what)
            return float(self.M["total"])
        m = re.fullmatch(r"(bar|beat|line|frame):(\d+)(?:\+(\d+))?(\.end)?", s)
        if not m:
            raise SystemExit("%s: not a time: %r (bar:N, bar:N+K, beat:N, line:N, line:N.end, frame:N, or seconds)" % (what, ref))
        kind, n, plus, end = m.group(1), int(m.group(2)), int(m.group(3) or 0), bool(m.group(4))
        if kind == "frame":
            return n / self.fps
        key = {"bar": "bars", "beat": "beats", "line": "lines"}[kind]
        rows = self.M.get(key)
        if not rows:
            raise SystemExit("%s: %r needs the bed's map (\"map\" in the shot list)" % (what, ref))
        if n >= len(rows):
            raise SystemExit("%s: %r: the map has only %d %s" % (what, ref, len(rows), key))
        if kind == "bar":
            t = rows[n]["film"]
            if plus:
                beats = self.M["beats"]
                i = min(range(len(beats)), key=lambda k: abs(beats[k] - t))
                if i + plus >= len(beats):
                    raise SystemExit("%s: %r runs past the last beat" % (what, ref))
                t = beats[i + plus]
            return t
        if kind == "beat":
            return rows[n]
        return rows[n]["end"] if end else rows[n]["film"]

    def frame(self, ref, what):
        return int(round(self.sec(ref, what) * self.fps))

    def nearest_beat(self, f):
        beats = self.M.get("beats") or []
        if not beats:
            return None
        t = f / self.fps
        i = min(range(len(beats)), key=lambda k: abs(beats[k] - t))
        return i, (t - beats[i]) * 1000.0


def place(where, W, H, w, h):
    m = int(round(0.05 * min(W, H) * 1.6))
    xs = {"left": m, "right": W - m - w, "centre": (W - w) // 2, "center": (W - w) // 2}
    ys = {"lower": H - m - h, "top": m, "upper": m, "centre": (H - h) // 2, "center": (H - h) // 2}
    if where in ("centre", "center"):
        return xs["centre"], ys["centre"]
    v, _, hz = where.partition("-")
    if v not in ys or hz not in xs:
        raise SystemExit("not a place for words: %r (lower-left, lower-right, top-left, top-right, centre)" % where)
    return xs[hz], ys[v]


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Build a film from a JSON shot list with ffmpeg.")
    ap.add_argument("shots", help="the shot list (JSON)")
    ap.add_argument("--out", required=True, help="the film to write; a new name for every new cut")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    a = ap.parse_args(argv)

    base = os.path.dirname(os.path.abspath(a.shots))
    with open(a.shots, encoding="utf-8") as f:
        L = json.load(f)
    rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)  # noqa: E731
    W, H = L.get("size", [1280, 720])
    fps = int(L.get("fps", 30))
    takes_dir = rel(L.get("takes", "."))
    M = None
    if L.get("map"):
        with open(rel(L["map"]), encoding="utf-8") as f:
            M = json.load(f)
    C = Clock(fps, M)
    stem = os.path.splitext(os.path.abspath(a.out))[0]
    outs = [os.path.abspath(a.out), stem + "-chapters.json", stem + "-cut-log.txt"]
    if not a.dry_run:
        there = [p for p in outs if os.path.exists(p)]
        if there:
            print("refused: %s already exists. A new cut goes under a new name (the last one may have been seen); "
                  "nothing was written." % os.path.basename(there[0]))
            return 2

    # ---- the plan: scenes and shots on frames
    log, chapters, inputs, cuts = [], [], [], []
    named, info = set(), {}
    f_prev = 0
    for sc in L["scenes"]:
        n = sc.get("n", len(chapters) + 1)
        f0, f1 = f_prev, C.frame(sc["until"], "scene %s until" % n)
        if f1 <= f0:
            raise SystemExit("scene %s ends (frame %d) before it starts (frame %d)" % (n, f1, f0))
        shots = sc.get("shots") or []
        if not shots:
            raise SystemExit("scene %s has no shot" % n)
        starts = [f0] + [C.frame(s["from"], "scene %s shot %d from" % (n, k + 1)) for k, s in enumerate(shots[1:])]
        if any(b <= a_ for a_, b in zip(starts, starts[1:])) or starts[-1] >= f1:
            raise SystemExit("scene %s: its shots' cuts must fall in order inside the scene (frames %s, scene %d-%d)"
                             % (n, starts, f0, f1))
        ends = starts[1:] + [f1]
        rows = []
        for k, (s, a_, b_) in enumerate(zip(shots, starts, ends)):
            path = os.path.join(takes_dir, s["take"])
            if not os.path.isfile(path):
                raise SystemExit("scene %s shot %d: no take named %s in %s" % (n, k + 1, s["take"], takes_dir))
            named.add(os.path.normcase(os.path.abspath(path)))
            if path not in info:
                info[path] = F.probe(path)
            pi = info[path]
            s_in = int(round(float(s.get("in", 0.0)) * fps))
            have = int(pi["duration"] * fps + 1e-6) - s_in
            need = b_ - a_
            if need > have:
                raise SystemExit("scene %s shot %d: %s holds %d frames after its in-point %.3f s; the window needs %d"
                                 % (n, k + 1, s["take"], have, s_in / fps, need))
            beat = C.nearest_beat(a_)
            seat = ""
            if beat and (a_ > 0):
                off = beat[1]
                seat = "beat %d %+.0f ms%s" % (beat[0], off, "  OFF BEAT" if abs(off) > 500.0 / fps else "")
            inputs.append(dict(path=path, start=s_in, frames=need, crop=s.get("crop")))
            rows.append(dict(take=s["take"], take_in=round(s_in / fps, 4), frames=[a_, b_ - 1], cut_on=seat))
            if a_ > 0:
                cuts.append((a_, n, k + 1, seat))
            log.append("scene %-4s shot %d  frames %5d-%5d (%5.2f s)  %-14s in %7.3f s  %s"
                       % (n, k + 1, a_, b_ - 1, need / fps, s["take"], s_in / fps, seat))
        words = []
        for s in sc.get("supers", []):
            g0 = C.frame(s.get("from", f0 / fps), "scene %s super from" % n) if "from" in s else f0
            g1 = C.frame(s["to"], "scene %s super to" % n) if "to" in s else f1
            if not (0 <= g0 < g1):
                raise SystemExit("scene %s: a super ends before it starts (%d-%d)" % (n, g0, g1))
            words.append(dict(text=s.get("text"), png=s.get("png") and rel(s["png"]), where=s.get("where", "lower-left"),
                              scale=int(s.get("scale", max(2, round(H / 90)))), frames=[g0, g1]))
        if sc.get("stamp"):
            words.append(dict(text=sc["stamp"].upper(), png=None, where=sc.get("stamp_where", "top-right"),
                              scale=max(1, round(H / 180)), frames=[f0, f1], stamp=True))
        chapters.append(dict(n=n, place=sc.get("place", ""), start=round(f0 / fps, 3), end=round(f1 / fps, 3),
                             frames=[f0, f1 - 1], words=[w["text"] for w in words if w["text"]], shots=rows,
                             stamp=sc.get("stamp")))
        sc["_words"] = words
        f_prev = f1
    total = f_prev
    unused = []
    if os.path.isdir(takes_dir):
        for fn in sorted(os.listdir(takes_dir)):
            p = os.path.normcase(os.path.abspath(os.path.join(takes_dir, fn)))
            if fn.lower().endswith(TAKE_EXT) and p not in named:
                unused.append(fn)
    log.append("")
    log.append("film: %d frames, %.3f s at %d fps, %d x %d; %d scenes, %d shots, %d cuts (%d OFF BEAT)"
               % (total, total / fps, fps, W, H, len(chapters), len(inputs), len(cuts),
                  sum(1 for c in cuts if "OFF BEAT" in c[3])))
    log.append("takes in the folder not named in the list (not used): %s" % (", ".join(unused) or "none"))
    if M:
        log.append("bed: %s, %.3f s; joins at %s" % (M.get("bed"), M.get("total", 0),
                                                     ", ".join("%.3f s (%.3f)" % (j["film"], j["score"]) for j in M.get("joins", []) if "film" in j) or "none"))
    print("\n".join(log))
    if a.dry_run:
        print("(dry run: nothing written)")
        return 0

    # ---- the words as pictures, the graph, one ffmpeg run
    tmp = tempfile.mkdtemp(prefix="cut-")
    try:
        args = [F.FFMPEG, "-v", "error", "-y"]
        for inp in inputs:
            args += ["-i", inp["path"]]
        graph, labels = [], []
        for k, inp in enumerate(inputs):
            crop = ""
            if inp["crop"]:
                x, y, w, h = inp["crop"]
                crop = "crop=%d:%d:%d:%d," % (w, h, x, y)
            graph.append("[%d:v]fps=%d,trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,%s"
                         "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,format=yuv420p[v%d]"
                         % (k, fps, inp["start"], inp["start"] + inp["frames"], crop, W, H, W, H, k))
            labels.append("[v%d]" % k)
        graph.append("%sconcat=n=%d:v=1:a=0[base]" % ("".join(labels), len(inputs)))
        cur, nin = "base", len(inputs)
        for sc in L["scenes"]:
            for w in sc["_words"]:
                if w["png"]:
                    png = w["png"]
                    with open(png, "rb") as fh:
                        head = fh.read(24)
                    pw, ph = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
                else:
                    pw, ph, rgba = F.text_rgba(w["text"], w["scale"], box=(16, 14, 20, 210) if w.get("stamp") else None,
                                               pad=w["scale"] * 3 if w.get("stamp") else 0)
                    png = os.path.join(tmp, "w%03d.png" % nin)
                    F.write_png(png, pw, ph, rgba)
                x, y = place(w["where"], W, H, pw, ph)
                args += ["-i", png]
                t0, t1 = (w["frames"][0] - 0.5) / fps, (w["frames"][1] - 0.5) / fps
                graph.append("[%s][%d:v]overlay=x=%d:y=%d:enable='between(t,%.4f,%.4f)'[o%d]" % (cur, nin, x, y, t0, t1, nin))
                cur = "o%d" % nin
                nin += 1
        maps = ["-map", "[%s]" % cur]
        if L.get("music"):
            args += ["-i", rel(L["music"])]
            graph.append("[%d:a]apad[aout]" % nin)
            maps += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
        text = ";".join(graph)
        if len(text) < 24000:                       # inline: every ffmpeg version takes it
            args += ["-filter_complex", text]
        else:                                       # too long for a command line: from a file (ffmpeg 7 or newer)
            script = os.path.join(tmp, "graph.txt")
            with open(script, "w", encoding="utf-8") as fh:
                fh.write(text)
            args += ["-/filter_complex", script]
        args += maps + [
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps),
            "-frames:v", str(total), "-t", "%.4f" % (total / fps), "-movflags", "+faststart", os.path.abspath(a.out)]
        F.run(args)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    got = F.probe(a.out)
    log.append("written: %s, %d frames (%s)" % (os.path.basename(a.out), got["frames"],
                                                "as planned" if got["frames"] == total else "PLANNED %d" % total))
    print(log[-1])
    film_rel = os.path.basename(a.out)
    with open(outs[1], "w", encoding="utf-8") as fh:
        json.dump(dict(title=L.get("title", ""), film=film_rel, fps=fps, frames=total, total_s=round(total / fps, 3),
                       size=[W, H], music=L.get("music"), chapters=chapters), fh, indent=1, ensure_ascii=False)
    with open(outs[2], "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")
    return 0 if got["frames"] == total else 1


if __name__ == "__main__":
    sys.exit(main())
