#!/usr/bin/env python3
"""beats.py: read a record from its signal: its tempo, beats and bars, how its bars group into sections, and its sung lines.

Needs:  Python 3.8+ and numpy; ffmpeg on PATH (filmlib.py beside this file).
Fits:   the first step of cutting a film to a record: every cut, join and word is later placed on the bars this writes.
Taken:  6 Dec 2026.

    python beats.py RECORD [--near BPM] [--meter 4] [--srt FILE | --srt auto] [--voice] [--out beats.json]

What it measures, and how:

  tempo      the spectral flux of the record (log magnitude, half-wave rectified, a local mean taken off) at 11025 Hz,
             hop 128; the tempo is the lag where the flux's autocorrelation is strongest at one, two and four beats,
             searched over 0.8 to 1.25 of --near (or 60 to 180 BPM without it: then it may be half or double what a
             listener taps). Never copied from the prompt or the sleeve.
  beats      a dynamic-programming beat tracker on the same flux (each beat the best onset about one period after the
             last), so a record that drifts is followed rather than gridded.
  bars       every beat is refined to its attack (the loudest point just after the tracked beat, then back to where
             the level first rose half way to it), and the beat in each group of --meter that carries the most low-band
             energy is the downbeat. That refined time is the bar line every join and cut is placed on.
  per bar    loudness (dB, relative to the loudest bar), low / mid / high band levels, and a feature vector (12-note
             chroma for harmony, 24 log bands for timbre). Their cosine similarity, bar against bar, is the matrix
             joins.py scores joins with.
  sections   boundaries where the similarity matrix changes (a checkerboard novelty curve, peaks at least four bars
             apart); each section is labelled with a letter, and a section like an earlier one gets the earlier letter.
  lines      sung-line times from a timed lyric file (--srt FILE), or from the record's own lyric or subtitle track
             (--srt auto: the first subtitle stream in the file, if it has one). Each line is placed on its bar and beat.
             Lines in square brackets are kept as directions, not as sung lines.
  voice      with --voice, a rough per-bar share of sustained, centred energy in the voice band (250 to 3500 Hz): a
             way to find unsung bars when there is no lyric track. It needs a stereo mix and is a hint, not a fact.

Writes one JSON file (default: <record name>-beats.json in the current folder) and prints a table, one bar a line.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import filmlib as F  # noqa: E402

ASR, AHOP, NFFT = 11025, 128, 1024
AFR = ASR / AHOP


def mono(path):
    return np.frombuffer(F.pcm(path, ASR, 1), np.float32).astype(np.float64)


def spectra(x):
    """(frame times, flux, low-band flux, magnitude spectra, bin freqs), in blocks so a long record fits in memory."""
    win = np.hanning(NFFT)
    f = np.fft.rfftfreq(NFFT, 1.0 / ASR)
    nfr = max(0, (len(x) - NFFT) // AHOP + 1)
    S = np.empty((nfr, len(f)), np.float32)
    for a in range(0, nfr, 4096):
        b = min(nfr, a + 4096)
        idx = np.arange(a, b)[:, None] * AHOP + np.arange(NFFT)[None, :]
        S[a:b] = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    L = np.log1p(100 * S)
    d = np.maximum(0, np.diff(L, axis=0))
    full = np.concatenate([[0], d.sum(axis=1)])
    low = np.concatenate([[0], d[:, f < 150].sum(axis=1)])
    k = max(1, int(0.5 * AFR))
    ker = np.ones(k) / k
    full = np.maximum(0, full - np.convolve(full, ker, "same"))
    low = np.maximum(0, low - np.convolve(low, ker, "same"))
    t = (np.arange(len(full)) * AHOP + NFFT / 2) / ASR
    return t, full, low, S, f


def tempo(env, near=None):
    e = env - env.mean()
    n = len(e)
    F_ = np.fft.rfft(e, 2 * n)
    ac = np.fft.irfft(F_ * np.conj(F_))[:n]

    def score(bpm):
        lag = 60 * AFR / bpm
        v = 0.0
        for m, w in ((1, 1.0), (2, 0.6), (4, 0.4)):
            i = int(lag * m)
            fr = lag * m - i
            if i + 1 < n:
                v += w * (ac[i] * (1 - fr) + ac[i + 1] * fr)
        if near:
            v *= 0.5 + 0.5 * math.exp(-0.5 * (math.log2(bpm / near) / 0.1) ** 2)
        return v

    lo, hi = (near * 0.8, near * 1.25) if near else (60.0, 180.0)
    grid = np.arange(lo, hi, 0.02)
    best = float(grid[int(np.argmax([score(b) for b in grid]))])
    # past the frame grid: the autocorrelation's peak at 8, 16 and 32 beats, placed between frames by a parabola
    lag = 60 * AFR / best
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
    good = [v for v in est if abs(v - best) / best < 0.02]
    return float(np.median(good)) if good else best


def track(env, bpm, tight=100.0):
    """Ellis's dynamic-programming beat tracker: the frame indices of the beats."""
    p = 60 * AFR / bpm
    o = env / (env.std() + 1e-9)
    n = len(o)
    C = np.zeros(n)
    B = -np.ones(n, int)
    taus = np.arange(int(round(p / 2)), int(round(2 * p)) + 1)
    pen = -tight * np.log(taus / p) ** 2
    for t in range(n):
        cand = t - taus
        ok = cand >= 0
        if not ok.any():
            C[t] = o[t]
            continue
        sc = C[cand[ok]] + pen[ok]
        j = int(np.argmax(sc))
        C[t], B[t] = o[t] + sc[j], cand[ok][j]
    t = n - 1 - int(np.argmax(C[::-1][:int(p)]))
    out = [t]
    while B[t] >= 0:
        t = B[t]
        out.append(t)
    return np.array(out[::-1])


def attack(x, t, before=0.020, after=0.080):
    """The hit itself, not the analysis frame: the loudest point in a short window round t (the flux frames run a few
    tens of ms early, so the window reaches further after t than before), then back to where the level first rose past
    half way from the floor before it to that peak."""
    if t < NFFT / ASR:              # no analysis frame is centred earlier than this: reach back to the file's start
        before = t
    a, b = max(0, int((t - before) * ASR)), min(len(x), int((t + after) * ASR))
    if b - a < 8:
        return t
    env = np.convolve(np.abs(x[a:b]), np.ones(22) / 22, "same")      # about 2 ms
    ip = int(np.argmax(env))
    if env[ip] <= 0:
        return t
    floor = float(env[:ip + 1].min())
    thr = floor + 0.5 * (float(env[ip]) - floor)
    i = ip
    while i > 0 and env[i - 1] >= thr:
        i -= 1
    return (a + i) / ASR


def parse_srt(text):
    out = []
    for blk in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        ls = blk.strip().splitlines()
        tl = next((l for l in ls if "-->" in l), None)
        if not tl:
            continue
        m = re.match(r"\s*(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", tl)
        if not m:
            continue
        g = [int(v) for v in m.groups()]
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        words = " ".join(ls[ls.index(tl) + 1:]).strip()
        if words:
            out.append((a, b, words))
    return out


def lyric_lines(record, srt):
    if not srt:
        return []
    if srt == "auto":
        try:
            text = F.run([F.FFMPEG, "-v", "error", "-i", record, "-map", "0:s:0", "-f", "srt", "-"]).decode("utf-8", "replace")
        except SystemExit:
            print("--srt auto: the record has no lyric or subtitle track; no lines read", file=sys.stderr)
            return []
    else:
        with open(srt, encoding="utf-8-sig") as f:
            text = f.read()
    return parse_srt(text)


def voice_per_bar(record, downs, end):
    """Per bar, dB of sustained centred voice-band energy over all voice-band energy (a hint for unsung bars)."""
    SR, N2, H2 = 22050, 2048, 512
    x = np.frombuffer(F.pcm(record, SR, 2), np.float32).reshape(-1, 2).astype(np.float64)
    f = np.fft.rfftfreq(N2, 1.0 / SR)
    band = (f >= 250) & (f < 3500)
    win = np.hanning(N2)
    nfr = max(0, (len(x) - N2) // H2 + 1)
    vox, tot = np.zeros(nfr), np.zeros(nfr)
    pad = 4
    for a in range(0, nfr, 2048):
        b = min(nfr, a + 2048)
        a0, b0 = max(0, a - pad), min(nfr, b + pad)
        idx = np.arange(a0, b0)[:, None] * H2 + np.arange(N2)[None, :]
        L = np.fft.rfft(x[idx, 0] * win, axis=1)[:, band]
        R = np.fft.rfft(x[idx, 1] * win, axis=1)[:, band]
        mL, mR = np.abs(L), np.abs(R)
        coh = 2 * np.abs(L * np.conj(R)) / (mL ** 2 + mR ** 2 + 1e-12)
        bal = np.minimum(mL, mR) / (np.maximum(mL, mR) + 1e-12)
        M = 0.5 * (mL + mR)
        C = M * np.clip((coh - 0.85) / 0.15, 0, 1) * np.clip((bal - 0.7) / 0.3, 0, 1)
        P = np.pad(C, ((pad, pad), (0, 0)), mode="edge")
        Ht = np.median(np.lib.stride_tricks.sliding_window_view(P, 9, axis=0), axis=-1)
        Q = np.pad(C, ((0, 0), (pad, pad)), mode="edge")
        Pf = np.median(np.lib.stride_tricks.sliding_window_view(Q, 9, axis=1), axis=-1)
        harm = np.where(Ht >= Pf, C, 0.0)
        s = slice(a - a0, a - a0 + (b - a))
        vox[a:b] = (harm[s] ** 2).sum(axis=1)
        tot[a:b] = (M[s] ** 2).sum(axis=1)
    t = (np.arange(nfr) * H2 + N2 / 2) / SR
    out = []
    for j, d in enumerate(downs):
        e = downs[j + 1] if j + 1 < len(downs) else end
        m = (t >= d) & (t < e)
        out.append(round(float(10 * np.log10(vox[m].mean() + 1e-12) - 10 * np.log10(tot[m].mean() + 1e-12)), 1)
                   if m.any() else None)
    return out


def sections(Sim, min_len=4):
    n = len(Sim)
    if n < 2 * min_len:
        return [(0, n - 1)]
    k = min_len
    g = np.outer(np.hanning(2 * k + 2)[1:-1], np.hanning(2 * k + 2)[1:-1])
    sign = np.ones((2 * k, 2 * k))
    sign[:k, k:] = -1
    sign[k:, :k] = -1
    ker = g * sign
    P = np.pad(Sim, k, mode="edge")
    nov = np.array([float((P[i:i + 2 * k, i:i + 2 * k] * ker).sum()) for i in range(n)])
    thr = nov.mean() + 0.5 * nov.std()
    cuts = []
    for i in np.argsort(-nov):
        if nov[i] < thr or i == 0:
            continue
        if all(abs(i - c) >= min_len for c in cuts):
            cuts.append(int(i))
    cuts = sorted(cuts)
    bounds = [0] + cuts + [n]
    return [(bounds[i], bounds[i + 1] - 1) for i in range(len(bounds) - 1)]


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Tempo, beats, bars, sections and sung lines of a record, from its signal.")
    ap.add_argument("record", help="the record (any file ffmpeg reads)")
    ap.add_argument("--near", type=float, help="the tempo you expect, BPM: the search runs 0.8 to 1.25 of it")
    ap.add_argument("--meter", type=int, default=4, help="beats a bar (default 4)")
    ap.add_argument("--srt", help="a timed lyric file (.srt), or 'auto' for the record's own lyric or subtitle track")
    ap.add_argument("--voice", action="store_true", help="add the per-bar voice hint (needs a stereo mix; slower)")
    ap.add_argument("--out", help="the JSON to write (default <record name>-beats.json here)")
    ap.add_argument("--quiet", action="store_true", help="no bar table")
    a = ap.parse_args(argv)

    x = mono(a.record)
    dur = len(x) / ASR
    t, env, low, S, f = spectra(x)
    bpm = tempo(env, a.near)
    bi = track(env, bpm)
    rms = np.sqrt(np.convolve(x ** 2, np.ones(ASR // 10) / (ASR // 10), "same"))
    on = np.nonzero(rms > 0.05 * rms.max())[0]
    bt = t[bi]
    keep = (bt >= on[0] / ASR - 0.1) & (bt <= on[-1] / ASR + 0.1)
    bt, bi = bt[keep], bi[keep]

    def pk(arr):
        return np.array([arr[max(0, j - 2):j + 3].max() for j in bi])
    lo_, fu = pk(low), pk(env)
    m_ = a.meter
    phase_score = [float(lo_[k::m_].mean() + 0.5 * fu[k::m_].mean()) if len(lo_[k::m_]) else 0.0 for k in range(m_)]
    phase = int(np.argmax(phase_score))
    beats = [round(attack(x, float(v)), 4) for v in bt]
    downs = [beats[i] for i in range(phase, len(beats), m_)]
    beat_len = float(np.median(np.diff(bt))) if len(bt) > 1 else 60.0 / bpm
    end = min(dur, downs[-1] + m_ * beat_len) if downs else dur

    # per-bar features
    st = (np.arange(S.shape[0]) * AHOP + NFFT / 2) / ASR
    E = (S.astype(np.float64) ** 2)
    sel = (f >= 60) & (f < 2000)
    pc = (np.round(12 * np.log2(f[sel] / 440.0)) % 12).astype(int)
    edges = np.geomspace(40, ASR / 2 * 0.95, 25)
    feats, rows = [], []
    for j, d in enumerate(downs):
        e = downs[j + 1] if j + 1 < len(downs) else end
        m = (st >= d) & (st < e)
        if not m.any():
            m = np.abs(st - d) == np.abs(st - d).min()
        chroma = np.array([E[m][:, sel][:, pc == k].sum(axis=1).mean() for k in range(12)])
        chroma = chroma / (np.linalg.norm(chroma) + 1e-9)
        tim = np.array([np.log10(E[m][:, (f >= lo) & (f < hi)].sum(axis=1).mean() + 1e-9) for lo, hi in zip(edges[:-1], edges[1:])])
        feats.append(np.concatenate([chroma * 3.0, (tim - tim.mean()) / 2.0]))
        seg = x[int(d * ASR):int(e * ASR)]

        def db(v):
            return 10 * math.log10(float(v) + 1e-12)
        rows.append(dict(i=j, t=d, len=round(e - d, 4), db=db((seg ** 2).mean() if len(seg) else 0.0),
                         low=db(E[m][:, f < 150].sum(axis=1).mean()), mid=db(E[m][:, (f >= 300) & (f < 3000)].sum(axis=1).mean()),
                         hi=db(E[m][:, f >= 3000].sum(axis=1).mean())))
    Fm = np.array(feats)
    Fn = Fm / (np.linalg.norm(Fm, axis=1, keepdims=True) + 1e-9)
    Sim = Fn @ Fn.T
    top = max(r["db"] for r in rows) if rows else 0.0
    for r in rows:
        for k in ("db", "low", "mid", "hi"):
            r[k] = round(r[k] - top, 2)

    # sections, lettered by likeness
    secs, letters = [], []
    for s0, s1 in sections(Sim):
        v = Fn[s0:s1 + 1].mean(axis=0)
        v = v / (np.linalg.norm(v) + 1e-9)
        lab = None
        for (p0, p1, plab, pv) in letters:
            if float(v @ pv) > 0.95:
                lab = plab
                break
        if lab is None:
            lab = chr(ord("A") + len({l[2] for l in letters}))
        letters.append((s0, s1, lab, v))
        secs.append(dict(first_bar=s0, last_bar=s1, label=lab, start=downs[s0]))
    for s in secs:
        for b in range(s["first_bar"], s["last_bar"] + 1):
            rows[b]["section"] = s["label"]

    # sung lines on bars and beats
    lines = []
    for (la, lb, words) in lyric_lines(a.record, a.srt):
        bar = max([j for j, d in enumerate(downs) if d <= la + 0.05] or [0])
        bt_in = max([k for k, b in enumerate(beats) if b <= la + 0.05] or [0])
        lines.append(dict(start=round(la, 3), end=round(lb, 3), text=words, bar=bar,
                          beat_in_bar=(bt_in - phase) % m_ + 1, direction=words.startswith("[")))
    for r in rows:
        r["lines"] = [l["text"] for l in lines if not l["direction"] and r["t"] - 0.05 <= l["start"] < r["t"] + r["len"] - 0.05]
    if a.voice:
        for r, v in zip(rows, voice_per_bar(a.record, downs, end)):
            r["voice"] = v

    out = a.out or os.path.splitext(os.path.basename(a.record))[0] + "-beats.json"
    J = dict(record=os.path.basename(a.record), duration=round(dur, 3), bpm=round(bpm, 2), beat=round(beat_len, 4),
             meter=m_, downbeat_phase=phase, beats=[round(b, 4) for b in beats], bars=rows, sections=secs, lines=lines,
             similarity=[[round(float(v), 3) for v in r] for r in Sim])
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(J, fh, indent=1, ensure_ascii=False)
    print("%s: %.3f s; %.2f BPM (beat %.4f s); %d beats, %d bars of %d; downbeat on beat %d of each group; %d sections; "
          "%d sung lines -> %s" % (J["record"], dur, bpm, beat_len, len(beats), len(rows), m_, phase + 1, len(secs),
                                   sum(1 for l in lines if not l["direction"]), out))
    if not a.quiet:
        print("%4s %9s %6s %6s %3s %s" % ("bar", "time", "len", "dB", "sec", "lines"))
        for r in rows:
            v = (" voice %5.1f" % r["voice"]) if r.get("voice") is not None else ""
            bar = "#" * max(0, int((r["db"] + 30) * 1.2))
            print("%4d %9.3f %6.3f %6.1f %3s %-36s%s %s" % (r["i"], r["t"], r["len"], r["db"], r.get("section", ""), bar, v,
                                                         " | ".join(r["lines"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
