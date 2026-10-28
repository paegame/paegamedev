#!/usr/bin/env python3
"""measure_loudness.py: integrated loudness (LUFS) and true peak (dBTP) of audio files, and the straight gain to a target.

Needs:  Python 3.8+ and numpy; PyAV (`pip install av`) only for files that are not WAV.
Fits:   before and after any change to the game's audio, and before a track is published: measure, then gain.
Taken:  28 Oct 2026.

    python measure_loudness.py FILE_OR_FOLDER [...]                 # summary per group
    python measure_loudness.py --files FOLDER                       # every file, then the summary
    python measure_loudness.py --target -14 --ceiling -1.5 song.wav # plus the straight gain to the target
    python measure_loudness.py --group "^VO_([A-Za-z0-9]+)_" FOLDER  # group by a regex on the file name

Two numbers per file:

  * INTEGRATED LOUDNESS, an approximation of ITU-R BS.1770-4 / EBU R 128.
    It is an APPROXIMATION and the report says so: the K-weighting and the
    two gates are implemented here as the standard describes them, but this
    is not a certified meter: no multichannel weighting beyond mono/stereo,
    and nothing has been checked against the EBU test set. It is accurate
    enough for the questions asked of it: is a speech file at -12 LUFS or at
    -18, and are a hundred of them within a decibel of each other.

    The chain is the standard's: a high-shelf ("stage 1", +4 dB above about
    1.5 kHz, the head's own response) and a high-pass ("stage 2", RLB, about
    38 Hz), both as biquads whose coefficients are designed here for the
    file's own sample rate rather than the 48 kHz the tables are printed at.
    Then mean square over 400 ms blocks at 75% overlap, an absolute gate at
    -70 LUFS and a relative gate 10 LU under the ungated mean.

  * TRUE-PEAK-ish, the peak of the waveform 4x oversampled through a
    windowed-sinc interpolator. The sample peak of a file says nothing about
    what a DAC reconstructs between two samples; a file that measures -3.0
    dBFS on its samples can reconstruct above 0 dBFS, and that overshoot is
    what a speaker crackles on. 4x is what BS.1770-4 asks for at 44.1/48 kHz.

Both are reported in dB relative to full scale. LUFS is written "LUFS" and
true peak "dBTP" so the two are never confused in a commit message.

With --target, each file also gets the STRAIGHT GAIN (one number, no limiter, no compression) that brings it to
the target, capped so the true peak stays at or under --ceiling. When the cap bites, the report says where the
file lands instead: a quieter track stays quieter rather than being squashed to reach the number.
"""
import argparse
import glob
import math
import os
import re
import statistics
import sys
import wave

import numpy as np


# --------------------------------------------------------------------- read

def read_audio(path):
    """(samples as float32 per channel [n, ch], rate). WAV natively; anything
    else through PyAV, if it is installed."""
    if path.lower().endswith(".wav"):
        with wave.open(path, "rb") as w:
            ch, sw, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            raw = w.readframes(n)
        if sw == 2:
            x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        elif sw == 4:
            x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
        elif sw == 3:
            b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
            v = (b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16))
            v = np.where(v & 0x800000, v - 0x1000000, v)
            x = v.astype(np.float32) / 8388608.0
        elif sw == 1:
            x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        else:
            raise ValueError("%s: %d-byte samples" % (path, sw))
        return x.reshape(-1, ch), rate
    try:
        import av
        import array
    except ImportError:
        raise SystemExit("%s is not a WAV: install PyAV (pip install av) to read it" % path)
    c = av.open(path)
    s = c.streams.audio[0]
    rate = s.rate
    res = av.AudioResampler(format="flt", layout="mono", rate=rate)
    pcm = array.array("f")
    for fr in c.decode(s):
        for r in res.resample(fr):
            pcm.frombytes(bytes(r.planes[0])[: r.samples * 4])  # the plane carries padding past the samples
    for r in res.resample(None) or []:
        pcm.frombytes(bytes(r.planes[0])[: r.samples * 4])
    c.close()
    return np.asarray(pcm, dtype=np.float32).reshape(-1, 1), rate


# ------------------------------------------------------------ K-weighting

def biquad(x, b, a):
    """Direct form I. A sample-by-sample loop is slow in Python, so the
    feed-forward part is vectorised and only the two feedback taps loop.
    numpy has no lfilter, so this is the honest loop: a few seconds for a
    five-minute song."""
    y = np.empty_like(x)
    ff = np.convolve(x, b)[:len(x)]
    y1 = y2 = 0.0
    for i in range(len(x)):
        v = ff[i] - a[1] * y1 - a[2] * y2
        y[i] = v
        y2 = y1
        y1 = v
    return y


def k_weight(x, fs):
    """The two stages of BS.1770-4, designed at this sample rate."""
    # Stage 1: high shelf, +3.999843853973347 dB, f0 1681.974450955533 Hz.
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    K = math.tan(math.pi * f0 / fs)
    Vh = 10.0 ** (G / 20.0)
    Vb = Vh ** 0.4996667741545416
    a0 = 1.0 + K / Q + K * K
    b = [(Vh + Vb * K / Q + K * K) / a0, 2.0 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]
    a = [1.0, 2.0 * (K * K - 1.0) / a0, (1.0 - K / Q + K * K) / a0]
    y = biquad(x.astype(np.float64), b, a)
    # Stage 2: RLB high pass, f0 38.13547087602444 Hz.
    f0, Q = 38.13547087602444, 0.5003270373238773
    K = math.tan(math.pi * f0 / fs)
    d = 1.0 + K / Q + K * K
    b = [1.0, -2.0, 1.0]
    a = [1.0, 2.0 * (K * K - 1.0) / d, (1.0 - K / Q + K * K) / d]
    return biquad(y, b, a)


def integrated_lufs(xs, fs):
    """Gated integrated loudness. xs is [n, ch]; channel weights are 1.0,
    which is right for mono and for a stereo pair (BS.1770 gives L and R
    a weight of 1.0 each)."""
    block = int(round(0.400 * fs))
    step = block // 4  # 75% overlap
    n = xs.shape[0]
    if n < block:
        return float("-inf")
    z = np.zeros((n - block) // step + 1)
    for c in range(xs.shape[1]):
        y = k_weight(xs[:, c], fs)
        p = np.cumsum(np.concatenate(([0.0], y * y)))  # prefix sums: one pass per channel
        starts = np.arange(len(z)) * step
        z += (p[starts + block] - p[starts]) / block
    with np.errstate(divide="ignore"):
        lj = -0.691 + 10.0 * np.log10(np.maximum(z, 1e-30))
    keep = lj > -70.0  # absolute gate
    if not keep.any():
        return float("-inf")
    rel = -0.691 + 10.0 * math.log10(z[keep].mean()) - 10.0  # relative gate
    keep &= lj > rel
    if not keep.any():
        return float("-inf")
    return -0.691 + 10.0 * math.log10(z[keep].mean())


# --------------------------------------------------------------- true peak

_TAPS = None


def _sinc_taps(os_factor=4, half=16):
    """One windowed-sinc kernel per fractional phase."""
    global _TAPS
    if _TAPS is None:
        n = np.arange(-half, half + 1, dtype=np.float64)
        _TAPS = []
        for p in range(os_factor):
            t = n - p / float(os_factor)
            k = np.sinc(t) * np.hanning(len(t) + 2)[1:-1]
            _TAPS.append(k / k.sum())
    return _TAPS


def true_peak_db(xs, os_factor=4):
    """Peak of the 4x-oversampled reconstruction, in dBTP."""
    pk = 0.0
    for c in range(xs.shape[1]):
        x = xs[:, c].astype(np.float64)
        pk = max(pk, float(np.abs(x).max()) if len(x) else 0.0)
        for k in _sinc_taps(os_factor):
            pk = max(pk, float(np.abs(np.convolve(x, k, mode="same")).max()))
    return 20.0 * math.log10(max(pk, 1e-12))


def sample_peak_db(xs):
    return 20.0 * math.log10(max(float(np.abs(xs).max()) if xs.size else 0.0, 1e-12))


# ------------------------------------------------------------------ gain

def straight_gain(lufs, tp, target, ceiling):
    """(gain dB, resulting LUFS, resulting dBTP, capped?) for one straight gain, no limiter."""
    want = target - lufs
    room = ceiling - tp
    g = min(want, room)
    return g, lufs + g, tp + g, room < want


# ------------------------------------------------------------------ report

def measure(path):
    xs, fs = read_audio(path)
    return {"name": os.path.basename(path), "path": path, "rate": fs, "secs": xs.shape[0] / float(fs),
            "ch": xs.shape[1], "lufs": integrated_lufs(xs, fs), "tp": true_peak_db(xs), "peak": sample_peak_db(xs)}


AUDIO = ("*.wav", "*.mp3", "*.m4a", "*.flac", "*.ogg")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Integrated loudness and true peak of audio files.")
    ap.add_argument("targets", nargs="+", help="files or folders (a folder: every audio file in it)")
    ap.add_argument("--files", action="store_true", help="print every file, not just the summary")
    ap.add_argument("--group", help="a regex on the file name; group 1 names the group (default: the folder)")
    ap.add_argument("--target", type=float, help="the integrated loudness to reach, LUFS (e.g. -14)")
    ap.add_argument("--ceiling", type=float, default=-1.5, help="the true-peak ceiling for the gain, dBTP (default -1.5)")
    a = ap.parse_args(argv)

    paths = []
    for t in a.targets:
        if os.path.isdir(t):
            for pat in AUDIO:
                paths += sorted(glob.glob(os.path.join(t, pat)))
        else:
            paths.append(t)
    if not paths:
        raise SystemExit("no audio files found")
    rows = [measure(p) for p in paths]
    grp = re.compile(a.group) if a.group else None

    if a.files or a.target is not None:
        for r in rows:
            line = "%-34s %6.2f s  %7.2f LUFS  %6.2f dBTP  %6.2f dBFS peak" % (
                r["name"][:34], r["secs"], r["lufs"], r["tp"], r["peak"])
            if a.target is not None and math.isfinite(r["lufs"]):
                g, lu, tp, capped = straight_gain(r["lufs"], r["tp"], a.target, a.ceiling)
                line += "   gain %+.2f dB -> %.2f LUFS / %.2f dBTP%s" % (
                    g, lu, tp, "  (capped by the true peak: no limiter)" if capped else "")
            print(line)
        print()
    groups = {}
    for r in rows:
        m = grp.search(r["name"]) if grp else None
        if m:
            key = m.group(1) if m.groups() else m.group(0)
        else:
            key = os.path.basename(os.path.dirname(os.path.abspath(r["path"]))) or "-"
        groups.setdefault(key, []).append(r)
    print("%-16s %4s  %-24s  %-24s" % ("", "n", "integrated LUFS", "true peak dBTP"))
    print("%-16s %4s  %7s %7s %7s  %7s %7s %7s" % ("", "", "min", "med", "max", "min", "med", "max"))
    for k in sorted(groups):
        g = groups[k]
        L = sorted(r["lufs"] for r in g)
        P = sorted(r["tp"] for r in g)
        print("%-16s %4d  %7.2f %7.2f %7.2f  %7.2f %7.2f %7.2f" % (
            k[:16], len(g), L[0], statistics.median(L), L[-1], P[0], statistics.median(P), P[-1]))
    if len(rows) > 1 and len(groups) > 1:
        L = sorted(r["lufs"] for r in rows)
        P = sorted(r["tp"] for r in rows)
        print("%-16s %4d  %7.2f %7.2f %7.2f  %7.2f %7.2f %7.2f" % (
            "ALL", len(rows), L[0], statistics.median(L), L[-1], P[0], statistics.median(P), P[-1]))
    print("\n(integrated loudness is an approximation of ITU-R BS.1770-4, not a certified meter)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
