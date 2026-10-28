#!/usr/bin/env python3
"""measure_tempo.py: the tempo a record actually plays at, measured from its audio, against the tempo the game believes.

Needs:  Python 3.8+ and numpy; measure_loudness.py beside it (for reading audio files).
Fits:   whenever a generated record lands, before anything in the game steps on its beat (lights, dancers, cuts).
Taken:  28 Oct 2026.

    python measure_tempo.py song.wav [more.wav | folder ...]          # measured BPM per file
    python measure_tempo.py song.wav --brief 78                        # search near the tempo the prompt asked for
    python measure_tempo.py folder --table tempos.json                 # compare to a table; exit 1 if any is OFF
    python measure_tempo.py folder --table tempos.json --write         # write the measured tempos into the table

Why: a music generator does not play at the tempo its prompt asks for. A prompt that says 78 BPM can come back
at about 67.5, and anything in the game that was set from the prompt then steps off the record. So the tempo is
measured from the file, never copied from the brief.

How: the file is mixed to mono at 11025 Hz; the onset envelope is the spectral flux (log magnitude, half-wave
rectified, a local mean taken off) over 1024-sample frames at a hop of 128; the tempo is the lag where the
envelope's autocorrelation is strongest at one, two and four beats together, searched over 0.8-1.25 of the brief
in steps of 0.02 BPM, with a soft prior at the brief. With no brief, the search runs over 60-180 BPM with no prior,
and the result may be half or double the tempo a listener would tap: give a brief when you have one.

The brief for a file comes from --brief, else from a sidecar note beside it (<name>.md or <name>.txt holding
"NN BPM"), else none. The table is JSON, {"file name without extension": bpm, ...}; a value is OK when it is within
--tol BPM (default 0.15) of the measured tempo. A table row with no file on disk is listed as NO FILE and kept.
"""
import argparse
import glob
import json
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure_loudness import read_audio  # noqa: E402

ASR, AHOP = 11025, 128
AFR = ASR / AHOP
AUDIO = ("*.wav", "*.mp3", "*.m4a", "*.flac", "*.ogg")


def mono_at(path, sr=ASR):
    """The file as mono float64 at sr: a box filter and linear interpolation, enough for an onset envelope."""
    xs, fs = read_audio(path)
    x = xs.mean(axis=1).astype(np.float64)
    k = max(1, int(round(fs / float(sr))))
    if k > 1:
        x = np.convolve(x, np.ones(k) / k, mode="same")
    n_out = int(len(x) * sr / float(fs))
    return np.interp(np.arange(n_out) * (fs / float(sr)), np.arange(len(x)), x)


def onset(x):
    """The spectral flux (log magnitude, half-wave rectified, a local mean taken off)."""
    n = 1024
    if len(x) < n * 4:
        raise ValueError("too short to measure")
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::AHOP] * np.hanning(n)
    L = np.log1p(100 * np.abs(np.fft.rfft(frames, axis=1)))
    d = np.maximum(0, np.diff(L, axis=0))
    full = np.concatenate([[0], d.sum(axis=1)])
    k = int(0.5 * AFR)
    full = np.maximum(0, full - np.convolve(full, np.ones(k) / k, "same"))
    return full


def tempo(env, bpm0=None):
    """The autocorrelation at one, two and four beats; near bpm0 with a soft prior, or 60-180 with none."""
    e = env - env.mean()
    n = len(e)
    F = np.fft.rfft(e, 2 * n)
    ac = np.fft.irfft(F * np.conj(F))[:n]

    def score(bpm):
        lag = 60 * AFR / bpm
        v = 0.0
        for m, w in ((1, 1.0), (2, 0.6), (4, 0.4)):
            i = int(lag * m)
            fr = lag * m - i
            if i + 1 < n:
                v += w * (ac[i] * (1 - fr) + ac[i + 1] * fr)
        if bpm0:
            v *= 0.5 + 0.5 * math.exp(-0.5 * (math.log2(bpm / bpm0) / 0.1) ** 2)
        return v

    lo, hi = (bpm0 * 0.8, bpm0 * 1.25) if bpm0 else (60.0, 180.0)
    grid = np.arange(lo, hi, 0.02)
    coarse = float(grid[int(np.argmax([score(b) for b in grid]))])
    return refine(ac, coarse)


def refine(ac, bpm):
    """Sharpen the estimate past the frame grid: at 8, 16 and 32 beats, the autocorrelation's peak near the
    expected lag, placed between frames by a parabola through it and its neighbours. A lag of one frame in
    a few hundred is far finer than one frame in fifty, so the long multiples carry the precision."""
    n = len(ac)
    lag = 60 * AFR / bpm
    est = []
    for m in (8, 16, 32):
        c = int(round(lag * m))
        if c + 4 >= n:
            break
        w = 2 + m // 8
        i = c - w + int(np.argmax(ac[c - w:c + w + 1]))
        if 0 < i < n - 1:
            y0, y1, y2 = ac[i - 1], ac[i], ac[i + 1]
            den = y0 - 2 * y1 + y2
            p = i + (0.5 * (y0 - y2) / den if den != 0 else 0.0)
            est.append(60 * AFR * m / p)
    if not est:
        return bpm
    good = [e for e in est if abs(e - bpm) / bpm < 0.02]  # a peak that wandered to a neighbour is dropped
    return float(np.median(good)) if good else bpm


def sidecar_brief(path):
    stem = os.path.splitext(path)[0]
    for ext in (".md", ".txt"):
        if os.path.isfile(stem + ext):
            with open(stem + ext, encoding="utf-8", errors="replace") as f:
                m = re.search(r"(\d+(?:\.\d+)?) ?BPM", f.read())
            if m:
                return float(m.group(1))
    return None


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Measure the tempo a record plays at.")
    ap.add_argument("targets", nargs="+", help="audio files or folders")
    ap.add_argument("--brief", type=float, help="the tempo the prompt asked for, for every file given")
    ap.add_argument("--table", help="a JSON table {name: bpm} to compare against")
    ap.add_argument("--write", action="store_true", help="write the measured tempos into --table")
    ap.add_argument("--tol", type=float, default=0.15, help="OK within this many BPM (default 0.15)")
    a = ap.parse_args(argv)

    paths = []
    for t in a.targets:
        if os.path.isdir(t):
            for pat in AUDIO:
                paths += sorted(glob.glob(os.path.join(t, pat)))
        else:
            paths.append(t)
    table = {}
    if a.table and os.path.isfile(a.table):
        with open(a.table, encoding="utf-8") as f:
            table = json.load(f)

    results, off = {}, 0
    print("%-32s %7s %9s %7s  %s" % ("record", "brief", "measured", "table", ""))
    for p in paths:
        key = os.path.splitext(os.path.basename(p))[0]
        b = a.brief or sidecar_brief(p) or (table.get(key) if a.table else None)
        bpm = round(tempo(onset(mono_at(p)), b), 1)
        results[key] = bpm
        have = table.get(key)
        st = "" if have is None else ("OK" if abs(have - bpm) <= a.tol else "OFF")
        off += st == "OFF"
        print("%-32s %7s %9.1f %7s  %s" % (key[:32], "-" if b is None else "%g" % b, bpm,
                                           "-" if have is None else "%.1f" % have, st))
    for key in sorted(set(table) - set(results)):
        print("%-32s %7s %9s %7.1f  NO FILE" % (key[:32], "-", "-", table[key]))
    if a.table and a.write:
        table.update(results)
        with open(a.table, "w", encoding="utf-8") as f:
            json.dump(table, f, indent=1, sort_keys=True)
        print("wrote %d tempos into %s" % (len(results), a.table))
        return 0
    if a.table:
        print("\n%d measured: %d OFF (more than %.2f BPM from the table)" % (len(results), off, a.tol))
    return 1 if off else 0


if __name__ == "__main__":
    sys.exit(main())
