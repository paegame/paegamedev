#!/usr/bin/env python3
"""filmlib.py: the small pieces the film tools share: ffmpeg calls, a built-in pixel font, a PNG writer, raw-frame sheets.

Needs:  Python 3.8+, standard library only; ffmpeg and ffprobe on PATH (or named by $FFMPEG and $FFPROBE).
Fits:   imported by cut.py, sheets.py and the example; beats.py and joins.py use it to decode audio.
Taken:  6 Dec 2026.

Nothing here draws with a font file. Words in a film and labels on a sheet are drawn with a 5 by 7 pixel font held in
this file, scaled up by whole pixels, so the tools give the same picture on every machine and need no imaging library.
It is a plain block letter: good for proofs and for an example, not a typeface for a finished film (see cut.py's
--font-png hook for bringing your own lettering).
"""
import json
import os
import struct
import subprocess
import zlib

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")


# --------------------------------------------------------------------------------------------- ffmpeg

def run(cmd, data=None):
    """Run a command, return its stdout as bytes; raise with its stderr on failure."""
    p = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("command failed (%d): %s\n%s" % (p.returncode, " ".join(cmd[:6]) + " ...",
                                                          p.stderr.decode("utf-8", "replace")[-1500:]))
    return p.stdout


def probe(path):
    """width, height, fps, frames, duration of a video file's first video stream (duration from the container)."""
    out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", path])
    j = json.loads(out.decode("utf-8"))
    s = (j.get("streams") or [{}])[0]
    num, _, den = (s.get("r_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    dur = float(j.get("format", {}).get("duration") or 0.0)
    nb = s.get("nb_frames")
    frames = int(nb) if nb and str(nb).isdigit() else int(round(dur * fps))
    return {"width": int(s.get("width") or 0), "height": int(s.get("height") or 0), "fps": fps,
            "frames": frames, "duration": dur}


def audio_duration(path):
    out = run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(out.decode("utf-8").strip() or 0.0)


def pcm(path, sr, channels=1):
    """The file's first audio stream as little-endian float32 samples, interleaved, at sr (bytes)."""
    return run([FFMPEG, "-v", "error", "-i", path, "-map", "0:a:0", "-ac", str(channels), "-ar", str(sr),
                "-f", "f32le", "-"])


def frames_at(path, indices, width, height):
    """Raw rgb24 frames (bytes, width x height) at the given frame indices of a video, in index order.
    Frames are counted as the decoder delivers them (n in ffmpeg's select filter), so index k is the film's frame k."""
    idx = sorted(set(int(i) for i in indices))
    out, size = {}, width * height * 3
    for c in range(0, len(idx), 120):                       # a long select expression is split into chunks
        part = idx[c:c + 120]
        expr = "+".join("eq(n\\,%d)" % i for i in part)
        raw = run([FFMPEG, "-v", "error", "-i", path, "-an", "-vf",
                   "select='%s',scale=%d:%d:flags=area" % (expr, width, height),
                   "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
        got = [raw[k:k + size] for k in range(0, len(raw), size)]
        for i, fr in zip(part, got):
            out[i] = fr
    return out


def write_image(rgb, width, height, path, quality=3):
    """Write raw rgb24 bytes as a JPEG (quality 2 best to 31 worst, ffmpeg's -q:v) or PNG, by the path's extension."""
    q = [] if path.lower().endswith(".png") else ["-q:v", str(quality)]
    run([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (width, height),
         "-i", "-", "-frames:v", "1"] + q + ["-fflags", "+bitexact", "-flags:v", "+bitexact", path], data=bytes(rgb))


# --------------------------------------------------------------------------------------------- the pixel font

_G = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "#####|...#.|..#..|...#.|....#|#...#|.###.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    ".": ".....|.....|.....|.....|.....|.##..|.##..", ",": ".....|.....|.....|.....|.##..|..#..|.#...",
    ":": ".....|.##..|.##..|.....|.##..|.##..|.....", ";": ".....|.##..|.##..|.....|.##..|..#..|.#...",
    "-": ".....|.....|.....|#####|.....|.....|.....", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "/": ".....|....#|...#.|..#..|.#...|#....|.....", "'": "..#..|..#..|.#...|.....|.....|.....|.....",
    '"': ".#.#.|.#.#.|.....|.....|.....|.....|.....", "!": "..#..|..#..|..#..|..#..|..#..|.....|..#..",
    "?": ".###.|#...#|....#|...#.|..#..|.....|..#..", "(": "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
    ")": ".#...|..#..|...#.|...#.|...#.|..#..|.#...", "&": ".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#",
    "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.", "%": "##...|##..#|...#.|..#..|.#...|#..##|...##",
    "=": ".....|.....|#####|.....|#####|.....|.....", "_": ".....|.....|.....|.....|.....|.....|#####",
    "[": ".###.|.#...|.#...|.#...|.#...|.#...|.###.", "]": ".###.|...#.|...#.|...#.|...#.|...#.|.###.",
    "·": ".....|.....|.....|..#..|.....|.....|.....", " ": ".....|.....|.....|.....|.....|.....|.....",
}
GLYPHS = {k: [row for row in v.split("|")] for k, v in _G.items()}


def text_size(text, scale):
    lines = text.split("\n")
    w = max(len(l) for l in lines) * 6 * scale - scale
    h = len(lines) * 8 * scale - scale
    return max(w, 1), max(h, 1)


def text_rgba(text, scale=4, color=(240, 232, 214), shadow=(12, 10, 16), shadow_px=None, box=None, pad=0):
    """(width, height, RGBA bytes) of text in the pixel font, with a hard drop shadow so it reads on any picture.
    box=(r, g, b, a) puts the words on a filled panel with pad pixels round them (a stamp or a tag).
    Lower case is drawn as capitals; a character the font lacks is drawn as '?'."""
    sp = scale // 2 + 1 if shadow_px is None else shadow_px
    tw, th = text_size(text, scale)
    W, H = tw + sp + 2 * pad, th + sp + 2 * pad
    buf = bytearray(bytes(box) * (W * H)) if box else bytearray(W * H * 4)

    def plot(x0, y0, rgb):
        for y in range(y0, y0 + scale):
            row = (y * W + x0) * 4
            for k in range(scale):
                i = row + k * 4
                buf[i:i + 4] = bytes((rgb[0], rgb[1], rgb[2], 255))

    for layer, off, rgb in ((0, sp, shadow), (1, 0, color)):
        for li, line in enumerate(text.split("\n")):
            for ci, ch in enumerate(line.upper()):
                g = GLYPHS.get(ch, GLYPHS["?"])
                for gy, row in enumerate(g):
                    for gx, c in enumerate(row):
                        if c == "#":
                            plot((ci * 6 + gx) * scale + off + pad, (li * 8 + gy) * scale + off + pad, rgb)
    return W, H, bytes(buf)


def write_png(path, width, height, rgba):
    """A plain RGBA PNG, standard library only."""
    raw = b"".join(b"\x00" + rgba[y * width * 4:(y + 1) * width * 4] for y in range(height))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# --------------------------------------------------------------------------------------------- raw canvases

def canvas(width, height, rgb=(18, 16, 22)):
    return bytearray(bytes(rgb) * (width * height))


def paste(cv, cw, x, y, rgb, w, h):
    """Paste raw rgb24 bytes (w x h) into a canvas cw wide at (x, y)."""
    for r in range(h):
        a = ((y + r) * cw + x) * 3
        cv[a:a + w * 3] = rgb[r * w * 3:(r + 1) * w * 3]


def draw_text(cv, cw, ch_, x, y, text, scale=2, color=(240, 232, 214)):
    """Draw text into a canvas, opaque pixels only (no blending: fast enough for labels)."""
    W, H, rgba = text_rgba(text, scale, color)
    for r in range(H):
        yy = y + r
        if yy < 0 or yy >= ch_:
            continue
        for c in range(W):
            i = (r * W + c) * 4
            if rgba[i + 3] and 0 <= x + c < cw:
                a = (yy * cw + x + c) * 3
                cv[a:a + 3] = rgba[i:i + 3]
    return W, H


def fill(cv, cw, x, y, w, h, rgb):
    row = bytes(rgb) * w
    for r in range(h):
        a = ((y + r) * cw + x) * 3
        cv[a:a + w * 3] = row


def clock(t):
    """Seconds as m:ss.ss, the way a cut log and a sheet label give times."""
    return "%d:%05.2f" % (int(t // 60), t - 60 * int(t // 60))
