#!/usr/bin/env python3
"""make_pictures.py: draw the example wiki's three placeholder pictures as PNG files, with no library at all.

Needs:  Python 3.8+, standard library only.
Fits:   once, to make the example's pictures; they are committed beside this script, which is how they were made.
Taken:  6 Dec 2026, written for the example.

    python make_pictures.py            # writes harbour.png, lamp.png and town-map.png beside this file

The output is the same bytes on every run (no clock, no randomness), so a re-run never shows as a change.
"""
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def png(path, w, h, pixel):
    """Write a w x h RGB PNG; pixel(x, y) returns (r, g, b)."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw.extend(pixel(x, y))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
        f.write(chunk(b"IEND", b""))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def harbour(x, y, w=960, h=540):
    """Dusk over a harbour: the sky, a lighthouse on the breakwater, a row of lit lamps on the quay."""
    sea_top = 330
    if y < sea_top:
        c = mix((32, 36, 84), (236, 140, 88), y / sea_top)
    else:
        c = mix((40, 70, 96), (14, 26, 44), (y - sea_top) / (h - sea_top))
        if (x * 7 + y * 13) % 41 == 0:
            c = mix(c, (236, 160, 96), 0.5)                     # a glint on the water
    # the breakwater and the lighthouse
    if 300 <= y < 336 and 560 <= x < 900:
        c = (58, 52, 50)
    if 170 <= y < 300 and 700 <= x < 740 and (x - 700) > (y - 170) * 0.08 and (740 - x) > (y - 170) * 0.08:
        c = (226, 222, 210) if ((y - 170) // 26) % 2 == 0 else (178, 44, 40)
    if 150 <= y < 170 and 696 <= x < 744:
        c = (250, 226, 150)
    # the quay and its lamps
    if 352 <= y < 380 and x < 520:
        c = (70, 60, 56)
    for k in range(6):
        lx = 40 + k * 90
        if 296 <= y < 352 and lx <= x < lx + 4:
            c = (24, 22, 26)
        d = math.hypot(x - (lx + 2), y - 292)
        if d < 7:
            c = (255, 228, 150)
        elif d < 30:
            c = mix(c, (255, 200, 120), (30 - d) / 60)
    return c


def lamp(x, y, w=540, h=720):
    """One street lamp at dusk, its glow on a brick wall."""
    c = mix((44, 40, 70), (120, 76, 70), y / h)
    if ((y // 30) % 2 == 0 and x % 80 < 2) or ((y // 30) % 2 == 1 and (x + 40) % 80 < 2) or y % 30 < 2:
        c = mix(c, (30, 26, 40), 0.5)                            # mortar lines
    d = math.hypot(x - 270, y - 190)
    c = mix(c, (255, 214, 140), max(0.0, (220 - d) / 260))
    if 230 <= y < 690 and 262 <= x < 278:
        c = (22, 22, 26)                                         # the post
    if 150 <= y < 232 and 236 - (y - 150) * 0.2 <= x < 304 + (y - 150) * 0.2:
        c = (255, 236, 176) if 160 <= y < 224 and 246 <= x < 294 else (26, 24, 30)
    if y >= 690:
        c = (52, 48, 50)
    return c


def town_map(x, y, w=800, h=600):
    """A paper map of the town: the coast, three streets, the harbour, the lamp round in dots."""
    c = (236, 226, 200)
    coast = 380 + 60 * math.sin(x / 120.0)
    if y > coast:
        c = (156, 190, 204)
    if abs(y - coast) < 2:
        c = (90, 110, 120)
    for sx in (200, 400, 600):
        if abs(x - sx) < 4 and y < coast:
            c = (190, 120, 90)
    for sy in (120, 240):
        if abs(y - sy) < 4 and 120 < x < 680:
            c = (190, 120, 90)
    for k in range(12):
        px, py = 140 + k * 48, 120 if k % 2 == 0 else 240
        if math.hypot(x - px, y - py) < 7:
            c = (200, 140, 20)
    if (x < 6 or x >= w - 6 or y < 6 or y >= h - 6):
        c = (120, 96, 70)
    return c


def main():
    png(os.path.join(HERE, "harbour.png"), 960, 540, harbour)
    png(os.path.join(HERE, "lamp.png"), 540, 720, lamp)
    png(os.path.join(HERE, "town-map.png"), 800, 600, town_map)
    print("wrote harbour.png, lamp.png and town-map.png in %s" % HERE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
