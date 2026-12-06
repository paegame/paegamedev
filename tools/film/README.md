# film: cutting a film to a record, by agents who cannot hear or watch

- **What:** six small tools that take a film from a record and a pile of takes to a cut someone can review: the record
  read from its signal, joins scored, the cut built from a shot list held as data, frame sheets, a review page.
- **Needs:** Python 3.8 or newer; numpy 1.20 or newer for `beats.py` and `joins.py` only; ffmpeg and ffprobe 5.1 or
  newer on PATH (or named by `FFMPEG` and `FFPROBE`). No imaging library, no font file.
- **Fits:** between filming the takes and the person who decides watching the cut. See
  `docs/how-the-commercial-was-made.md` for the whole loop and what went wrong on the way.
- **Taken:** 6 Dec 2026.

## The problem

An AI agent can cut a film, but it cannot hear the music and it cannot watch the film play. Everything it decides has to
come from something it can read: numbers measured from the audio, frames pulled out as pictures, a shot list it can
check line by line. And everything a person must judge by ear or eye has to be handed to them as a short list of
places to look, not discovered by them on the first viewing.

## The approach

| Tool | What it does | Prints or writes |
|---|---|---|
| `beats.py` | reads a record: tempo (measured, not taken from the prompt), every beat, bar lines refined to the attack, per-bar loudness, sections by self-similarity, sung-line times from the record's own lyric track | `beats.json` and a bar table |
| `joins.py` | scores how well any bar can follow any other; for a running order of bar ranges, lists what an ear must check at each join; builds the bed with 50 ms equal-power crossfades on the bar lines | scores and notes; `bed.wav` and `bed-map.json` (every bar, beat and sung line on the film's clock) |
| `cut.py` | builds the film from a JSON shot list: named takes, their in-points, scenes and cuts seated on bars and beats, words timed to sung lines, a stamp on unfinished features, the bed | the film, its chapters, a cut log with every cut's distance from its beat |
| `sheets.py` | labelled frame sheets: each scene's first, middle and last frame and both sides of every cut, or every frame of one scene | `sheet-NN.jpg` and a list |
| `review_page.py` | one HTML page: the film, a scene list that seeks, the known faults with buttons to their moments, the joins and what to listen for | `index.html` (relative links only) |
| `filmlib.py` | the shared pieces: ffmpeg calls, a 5 by 7 pixel font, a PNG writer, raw-frame canvases | (imported) |

Rules the tools keep, each learned the hard way:

- **Only named takes are used.** A take sitting in the folder is not in the film until the shot list names it.
- **Cuts land on beats.** Every cut is reported against the nearest beat in milliseconds; more than half a frame away
  is marked `OFF BEAT` in the log.
- **A new cut goes under a new name.** `cut.py` refuses to write over a film, its chapters or its log, so the cut
  someone has already seen is never lost.
- **Faults are named, not hidden.** Unfinished features carry a stamp in the film; known faults are listed on the review
  page with a button to each.

## How to run it

The example needs nothing but the tools: its takes are ffmpeg test patterns and its record is a click track with a
wavering tone for a voice, all generated.

```sh
pip install numpy
cd example
python run_all.py            # every step below, printed as it runs; then open work/index.html
```

Or step by step, from `example/`:

```sh
python make_example.py                                        # media/: three takes, a 64 s record, its lyric track
python ../beats.py media/record.mka --near 120 --srt auto --out work/beats.json
python ../joins.py work/beats.json --into 24                   # what can lead into bar 24?
python ../joins.py work/beats.json --program 0-7,24-31 --record media/record.wav \
       --out work/bed.wav --map work/bed-map.json --fade-out 1.0
python ../cut.py shots.json --out work/film-v1.mp4 --dry-run   # the plan, every cut against its beat
python ../cut.py shots.json --out work/film-v1.mp4
python ../sheets.py work/film-v1.mp4 --chapters work/film-v1-chapters.json --out work/sheets-v1
python ../review_page.py work/film-v1-chapters.json --out work/index.html --notes notes.json \
       --map work/bed-map.json --sheet work/sheets-v1/sheet-01.jpg
```

On the example, `beats.py` reads 120.00 BPM and puts the bar lines within a few milliseconds of the true downbeats;
`joins.py` scores the join from bar 7 into bar 24 at 1.000 and flags a weaker program (a join under 0.80, two
mid-phrase entries, a sung line heard twice); `cut.py` writes 960 frames as planned, with no cut off its beat; a second
run to the same name is refused. The test card's own frame counter on the sheets shows each shot starting on the
take frame its in-point names.

`media/` and `work/` are made by the example and ignored by git.

## What it does not do

- **It does not judge the music.** A join's score says how alike the bars are; whether the join sounds right is for a
  person, and the tools only say where to listen and what for.
- **The voice hint is rough.** `beats.py --voice` guesses at sung bars from centred, sustained energy in a stereo mix.
  The record's own lyric track is the source to trust; without one, check the unsung bars by ear.
- **The lettering is a pixel font.** It is there so the tools need no font file. For a finished film, make the words as
  pictures in any tool and name them in the shot list (`"png"` in place of `"text"`).
- **It does not grade, stabilise or mix.** Takes are scaled and cropped to the film's size; the bed is used as built.
  Measure the finished film's loudness with `tools/audio/measure_loudness.py`.
- **Takes are read from their first frame.** Exact, but slow for very long takes: trim them first if that matters.
- **It does not film anything.** Getting takes out of a running game is its own job; see the doc for how the log of
  takes is kept.
