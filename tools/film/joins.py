#!/usr/bin/env python3
"""joins.py: score where a record can be cut and joined on its own bars, list what an ear must check, and build the bed.

Needs:  Python 3.8+ and numpy; ffmpeg on PATH (filmlib.py beside this file); a beats.json from beats.py.
Fits:   after beats.py and before cut.py: a film shorter or longer than its record is fitted here, on bar lines only.
Taken:  6 Dec 2026.

    python joins.py BEATS.json --score A B                    how well bar B can follow bar A
    python joins.py BEATS.json --into B [--top 10]            the bars that best lead into bar B
    python joins.py BEATS.json --after A [--top 10]           the bars that best follow bar A
    python joins.py BEATS.json --program "0-7,24-31"          score every join in a running order of bar ranges, and
          [--record FILE --out bed.wav --map bed-map.json]    with --record, write the bed and its map on the film's clock
          [--gain DB] [--fade-out S] [--phrase 4]

The score. beats.py gives every pair of bars a similarity (harmony and timbre, cosine, 0 to 1). Bar B following bar A
replaces A's own next bar (A+1) with B, and B's own last bar (B-1) with A, so the join scores
    J(A, B) = (S[A+1, B] + S[A, B-1]) / 2
the mean of how like A's own continuation B is, and how like B's own lead-in A is. The record's own joins (A -> A+1)
score 1.0 by this measure; a join under about 0.80 is a guess and is marked so.

What it cannot hear, it lists. For each join in a program the output says what a person should listen for: a guess (a
low score), a step in level (bar loudness either side differing by 3 dB or more), a sung line cut at the join, a section
entered in the middle of its phrase, and, for the whole program, any sung line heard twice. A machine score is where to
listen first, never a pass.

The bed (--record): each run of bars is taken from its first downbeat's attack to the attack after its last bar; joins
are 50 ms equal-power crossfades that end 4 ms before the incoming attack, so the new bar's first hit is never softened;
nothing is stretched or pitched. --gain applies one straight gain; --fade-out fades the last S seconds. The map
(--map) holds every segment, join and score, and every bar, beat and sung line on the film's clock (bars and beats
numbered from 0 in film order, lines from 0), which is what cut.py seats cuts and words on.
"""
import argparse
import json
import math
import os
import re
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import filmlib as F  # noqa: E402

SR = 48000
XF, PRE = 0.050, 0.004


def load(path):
    with open(path, encoding="utf-8") as f:
        B = json.load(f)
    B["S"] = np.array(B["similarity"])
    return B


def J(S, a, b):
    n = len(S)
    if not (0 <= a < n and 0 <= b < n) or a + 1 >= n or b - 1 < 0:
        return float("nan")
    return float(0.5 * (S[a + 1, b] + S[a, b - 1]))


def parse_program(text, nbars):
    segs = []
    for part in re.split(r"\s*,\s*", text.strip()):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise SystemExit("not a bar range: %r (write 0-7,24-31)" % part)
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if not (0 <= a <= b < nbars):
            raise SystemExit("bars %d-%d are outside the record's 0-%d" % (a, b, nbars - 1))
        if segs and segs[-1][1] + 1 == a:             # a continuation is no join
            segs[-1] = (segs[-1][0], b)
        else:
            segs.append((a, b))
    return segs


def bar_end(B, i):
    bars = B["bars"]
    return bars[i + 1]["t"] if i + 1 < len(bars) else bars[i]["t"] + bars[i]["len"]


def listen_for(B, a, b, phrase):
    """What a person should check at the join a -> b, in plain words."""
    out = []
    s = J(B["S"], a, b)
    if not (s >= 0.80):
        out.append("a guess (score under 0.80): listen to it before anything is cut to it")
    step = B["bars"][b]["db"] - B["bars"][a]["db"]
    if abs(step) >= 3:
        out.append("the level %s %.1f dB at the join: listen for a lurch" % ("rises" if step > 0 else "drops", abs(step)))
    t_out, t_in = bar_end(B, a), B["bars"][b]["t"]
    for l in B.get("lines", []):
        if l.get("direction"):
            continue
        if l["start"] < t_out - 0.05 < l["end"]:
            out.append("the sung line %r runs past the out point: listen for a clipped word" % l["text"])
        if l["start"] < t_in - 0.05 < l["end"]:
            out.append("the incoming bar enters the sung line %r part way: listen for a word without its start" % l["text"])
    if phrase and b % phrase:
        out.append("enters bar %d of a %d-bar phrase: listen for a phrase restarting in its middle" % (b % phrase + 1, phrase))
    return s, out


def wav_write(path, x, sr):
    y = np.clip(x, -1.0, 1.0)
    pcm = (y * 32767.0).round().astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def build(B, segs, record, gain_db, fade_out):
    X = np.frombuffer(F.pcm(record, SR, 2), np.float32).reshape(-1, 2).astype(np.float64)
    placed, film = [], 0.0
    for a, b in segs:
        ri, ro = B["bars"][a]["t"], bar_end(B, b)
        placed.append(dict(bars=[a, b], rec_in=round(ri, 4), rec_out=round(ro, 4), film_in=round(film, 4),
                           film_out=round(film + ro - ri, 4)))
        film += ro - ri
    total = film
    out = np.zeros((int(round(total * SR)) + 1, 2))
    for k, s in enumerate(placed):
        has_in, has_out = k > 0, k + 1 < len(placed)
        pre = XF + PRE if has_in else 0.0
        a_rec = s["rec_in"] - pre
        b_rec = s["rec_out"] - PRE if has_out else s["rec_out"]
        a_film = s["film_in"] - pre
        i0, n = int(round(a_film * SR)), int(round((b_rec - a_rec) * SR))
        src = X[max(0, int(round(a_rec * SR))): max(0, int(round(a_rec * SR))) + n].copy()
        tt = np.arange(len(src)) / SR + a_film
        g = np.ones(len(src))
        if has_in:
            g *= np.sin(np.clip((tt - (s["film_in"] - PRE - XF)) / XF, 0, 1) * np.pi / 2)
        if has_out:
            g *= np.cos(np.clip((tt - (s["film_out"] - PRE - XF)) / XF, 0, 1) * np.pi / 2)
        src *= g[:, None]
        j0, j1 = max(0, i0), min(len(out), i0 + len(src))
        out[j0:j1] += src[j0 - i0:j1 - i0]
    if fade_out:
        n = int(fade_out * SR)
        out[-n:] *= np.cos(np.linspace(0, 1, n) * np.pi / 2)[:, None]
    out *= 10 ** (gain_db / 20.0)
    return out, placed, total


def film_clock(B, placed):
    """Every bar, beat and sung line of the program, on the film's clock, in film order."""
    bars, beats, lines = [], [], []
    for s in placed:
        r0, r1, f0 = s["rec_in"], s["rec_out"], s["film_in"]
        for r in B["bars"]:
            if r0 - 0.03 <= r["t"] < r1 - 0.03:
                bars.append(dict(film=round(f0 + r["t"] - r0, 4), rec=r["t"], rec_bar=r["i"]))
        for t in B["beats"]:
            if r0 - 0.03 <= t < r1 - 0.03:
                beats.append(round(f0 + t - r0, 4))
        for l in B.get("lines", []):
            if not l.get("direction") and r0 - 0.05 <= l["start"] < r1 - 0.05:
                lines.append(dict(film=round(f0 + l["start"] - r0, 3), end=round(f0 + min(l["end"], r1) - r0, 3),
                                  text=l["text"], rec_bar=l["bar"]))
    return bars, sorted(set(beats)), lines


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Score joins on a record's bars, list what to listen for, build the bed.")
    ap.add_argument("beats", help="the record's beats.json (beats.py)")
    ap.add_argument("--score", nargs=2, type=int, metavar=("A", "B"), help="score bar B following bar A")
    ap.add_argument("--into", type=int, metavar="B", help="the best bars to lead into bar B")
    ap.add_argument("--after", type=int, metavar="A", help="the best bars to follow bar A")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--program", help="a running order of bar ranges, e.g. 0-7,24-31")
    ap.add_argument("--phrase", type=int, default=4, help="bars a phrase, for the mid-phrase note (default 4; 0: off)")
    ap.add_argument("--record", help="the record, to build the bed (the file beats.json was read from)")
    ap.add_argument("--out", help="the bed to write (WAV, 48 kHz stereo 16-bit)")
    ap.add_argument("--map", help="the bed's map to write (JSON, the film's clock)")
    ap.add_argument("--gain", type=float, default=0.0, help="one straight gain on the bed, dB")
    ap.add_argument("--fade-out", type=float, default=0.0, help="fade the bed's last S seconds")
    a = ap.parse_args(argv)
    B = load(a.beats)
    S, n = B["S"], len(B["bars"])

    if a.score:
        x, y = a.score
        s, notes = listen_for(B, x, y, a.phrase)
        print("%d -> %d: %.3f" % (x, y, s))
        for t in notes:
            print("  listen for:", t)
        return 0
    if a.into is not None or a.after is not None:
        rows = []
        for k in range(n):
            if a.into is not None and k not in (a.into - 1,):
                rows.append((J(S, k, a.into), "%d -> %d" % (k, a.into)))
            if a.after is not None and k not in (a.after + 1,):
                rows.append((J(S, a.after, k), "%d -> %d" % (a.after, k)))
        rows = sorted((r for r in rows if not math.isnan(r[0])), reverse=True)[:a.top]
        for s, what in rows:
            print("%.3f  %s%s" % (s, what, "" if s >= 0.80 else "   (a guess)"))
        return 0
    if not a.program:
        ap.error("give --score, --into, --after or --program")

    segs = parse_program(a.program, n)
    print("program: %s" % ", ".join("%d-%d" % s for s in segs))
    joins, worst = [], 1.0
    for (a0, a1), (b0, b1) in zip(segs, segs[1:]):
        s, notes = listen_for(B, a1, b0, a.phrase)
        worst = min(worst, s)
        joins.append(dict(out_of=a1, into=b0, score=round(s, 3), listen_for=notes))
        print("join %d -> %d  score %.3f" % (a1, b0, s))
        for t in notes:
            print("    listen for: %s" % t)
    heard = {}
    for a0, a1 in segs:
        for l in B.get("lines", []):
            if not l.get("direction") and a0 <= l["bar"] <= a1:
                heard.setdefault(l["text"].strip().lower(), []).append(l["bar"])
    twice = {k: v for k, v in heard.items() if len(v) > 1}
    for k, v in twice.items():
        print("listen for: the sung line %r is heard %d times (bars %s): a repeated line is the first thing an ear notices"
              % (k, len(v), ", ".join(map(str, v))))
    unsung = [s for s in segs if not any(s[0] <= l["bar"] <= s[1] for l in B.get("lines", []) if not l.get("direction"))]
    if B.get("lines"):
        print("unsung runs (safe to repeat or trim): %s" % (", ".join("%d-%d" % s for s in unsung) or "none"))
    if not a.record:
        print("(scores only: give --record and --out to build the bed)")
        return 0
    if not a.out:
        ap.error("--record needs --out")
    for p in (a.out, a.map):
        if p and os.path.abspath(p) == os.path.abspath(a.record):
            raise SystemExit("refusing to write over the record")
    out, placed, total = build(B, segs, a.record, a.gain, a.fade_out)
    peak = 20 * math.log10(max(1e-9, float(np.abs(out).max())))
    wav_write(a.out, out, SR)
    bars, beats, lines = film_clock(B, placed)
    jt = [p["film_in"] for p in placed[1:]]
    for j, t in zip(joins, jt):
        j["film"] = round(t, 4)
    M = dict(record=B.get("record"), bed=os.path.basename(a.out), total=round(total, 4), sr=SR, bpm=B["bpm"],
             program=[list(s) for s in segs], segments=placed, joins=joins, lines_heard_twice=twice, bars=bars,
             beats=beats, lines=lines, sample_peak_dbfs=round(peak, 2), gain_db=a.gain,
             crossfade=dict(ms=int(XF * 1000), ends_before_attack_ms=int(PRE * 1000)))
    if a.map:
        with open(a.map, "w", encoding="utf-8") as f:
            json.dump(M, f, indent=1, ensure_ascii=False)
    print("bed: %s, %.3f s, %d joins (lowest score %.3f), sample peak %.2f dBFS%s"
          % (a.out, total, len(joins), worst if joins else 1.0, peak, (", map " + a.map) if a.map else ""))
    if peak > -1.0:
        print("  the peak is over -1 dBFS: lower --gain, and measure the loudness (tools/audio/measure_loudness.py)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
