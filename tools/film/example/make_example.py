#!/usr/bin/env python3
"""make_example.py: make the example's takes and record from ffmpeg's own test sources, so the film tools run with no footage.

Needs:  Python 3.8+, standard library only; ffmpeg on PATH (or named by $FFMPEG) with its lavfi test sources.
Fits:   the first step of the example: python make_example.py, then python run_all.py (or the steps in ../README.md).
Taken:  6 Dec 2026.

    python make_example.py [--out DIR]          (default: media/ beside this file)

It writes, all made up and generated here:

  clip-a.mp4, clip-b.mp4, clip-c.mp4   three 12 s takes, 640 x 360, 30 fps: a moving test card, colour bars with a
                                       box crossing them, and a cellular pattern. Stand-ins for takes filmed from a game.
  record.wav                           a 64 s "record" at 120 BPM in 4/4: a kick on every downbeat, a click on every
                                       beat, a chord pad, and a held, wavering tone over bars 2-3 of each eight bars
                                       that stands in for a singer. Bars 0-7 and 16-23 are section A (one chord); bars
                                       8-15 and 24-31 are section B (another chord, with off-beat hats).
  record.srt                           the four "sung lines", timed, as a record's lyric track would give them. The
                                       first and third lines are the same words, as a chorus would be.
  record.mka                           the record with record.srt inside it as its own lyric track (for beats.py --srt auto).
"""
import argparse
import os
import subprocess
import sys

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
HERE = os.path.dirname(os.path.abspath(__file__))

LINES = [(4.0, 7.8, "Morning on the avenue"), (20.0, 23.8, "Lights along the water"),
         (36.0, 39.8, "Morning on the avenue"), (52.0, 55.8, "Home before the light")]


def ff(args):
    p = subprocess.run([FFMPEG, "-v", "error", "-y"] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("ffmpeg failed: %s" % p.stderr.decode("utf-8", "replace")[-800:])


def record_expr():
    """The record as one aevalsrc expression of t (seconds)."""
    kick = "0.9*sin(2*PI*55*t)*exp(-14*mod(t,2))"                       # every downbeat (a bar is 2 s)
    click = "0.30*sin(2*PI*1500*t)*exp(-80*mod(t,0.5))"                 # every beat (0.5 s)
    pad_a = "0.07*(sin(2*PI*261.63*t)+sin(2*PI*329.63*t)+sin(2*PI*392.0*t))"
    pad_b = "0.07*(sin(2*PI*220.0*t)+sin(2*PI*261.63*t)+sin(2*PI*329.63*t))+0.16*(2*random(1)-1)*exp(-120*mod(t+0.25,0.5))"
    pad = "if(eq(mod(floor(t/16),2),0),%s,%s)" % (pad_a, pad_b)
    voice = "0.14*between(mod(t,16),4,7.8)*sin(2*PI*440*t+0.9*sin(2*PI*5*t))"
    return "%s+%s+%s+%s" % (kick, click, pad, voice)


def srt_text():
    def ts(s):
        return "%02d:%02d:%02d,%03d" % (int(s // 3600), int(s % 3600 // 60), int(s % 60), int(round((s % 1) * 1000)))
    return "".join("%d\n%s --> %s\n%s\n\n" % (i + 1, ts(a), ts(b), w) for i, (a, b, w) in enumerate(LINES))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Make the example's takes and record from ffmpeg test sources.")
    ap.add_argument("--out", default=os.path.join(HERE, "media"), help="where to write (default media/ beside this file)")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    o = lambda n: os.path.join(a.out, n)  # noqa: E731
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30"]
    ff(["-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=12"] + enc + [o("clip-a.mp4")])
    ff(["-f", "lavfi", "-i", "smptebars=size=640x360:rate=30:duration=12", "-f", "lavfi", "-i", "color=c=white:size=48x48:rate=30",
        "-filter_complex", "[0][1]overlay=x='mod(t*150,600)':y=290:shortest=1"] + enc + [o("clip-b.mp4")])
    ff(["-f", "lavfi", "-i", "life=size=320x180:rate=30:mold=10:ratio=0.12:life_color=#e0b040:death_color=#20304a",
        "-vf", "scale=640:360:flags=neighbor", "-t", "12"] + enc + [o("clip-c.mp4")])
    ff(["-f", "lavfi", "-i", "aevalsrc=exprs='%s':sample_rate=48000:duration=64" % record_expr(),
        "-af", "volume=0.5", "-ac", "2", "-c:a", "pcm_s16le", o("record.wav")])
    with open(o("record.srt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(srt_text())
    ff(["-i", o("record.wav"), "-i", o("record.srt"), "-map", "0:a", "-map", "1:s", "-c:a", "copy", "-c:s", "srt",
        o("record.mka")])
    for n in ("clip-a.mp4", "clip-b.mp4", "clip-c.mp4", "record.wav", "record.srt", "record.mka"):
        print("wrote %-11s %9d bytes" % (n, os.path.getsize(o(n))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
