# How the commercial was made

- **What:** how a three-and-a-half-minute commercial for the game was planned, filmed and cut by AI agents that can
  neither hear the music nor watch the film play, and what went wrong on the way.
- **Needs:** nothing to read it; the tools it describes are in `tools/film/` (Python, numpy, ffmpeg).
- **Fits:** after a game has enough to show and before anything is posted: a film made the way a build is made, from
  data, with proof at every step and a person deciding at the end.
- **Taken:** 6 Dec 2026, from the eighth cut.

The finished film runs 3:32.8: 44 scenes, 6,385 frames at 30 frames a second, cut to the game's title track. No
gameplay was faked and nothing unfinished was hidden. Eight cuts were made over three days, each one kept beside the
one before it.

## The constraint

An agent cannot hear. It cannot watch a film at speed either: it sees still frames it has pulled out, and numbers it
has measured. So everything in the loop below is built so that the agent works from what it can read (a scene table, a
log of takes, a shot list, a bar table, frame sheets) and hands a person only what a person must judge, as a short list
of places to look and listen.

## The loop

### 1. The plan is a table

Before anything is filmed, the film is written as one row a scene: where and when it happens, what is seen, which
feature of the game it shows, the words on screen, the part of the record under it, whether the game can show it today
(it plays / it partly plays / not yet), what is missing, and the fallback if a take cannot be had. A made-up row:

| # | Act | Seconds | Place and hour | What is seen | Shows | Words | Music | Today | Fallback |
|---|---|---|---|---|---|---|---|---|---|
| 12 | The city | 46-51 | the bus stop on a main street, afternoon | she waits; the bus sweeps in and stops | buses | THREE BUS LINES. | chorus, bar 2 | plays | the stop without the bus, words unchanged |

The table is what the person approves. It is also how the gaps show up early: a scene marked "not yet" is either cut
or becomes work for the game before the shoot.

### 2. Takes are filmed from the running game, and logged

The takes are filmed by agents driving the game with nobody at the controls: the game starts off screen, the clock is
held at the scene's hour, the camera and the people are placed by commands, and each take is recorded to a file. Every
take gets one line in a log, written by the agent that filmed it:

```text
take    | scene | who is in frame, how they look        | hour        | switches and commands     | camera, length | what is seen, by the second; the best seconds
s12b.mp4 | 12    | her, level 3 coat and hat; a driver   | day 11 15:00 | bus line 3 on, crowd off | street, 9 s    | 0-3 empty stop; 3.0 the bus enters left; 5.3 it stops; best 2.8-6.0
```

The log is what the editor reads instead of watching. A take's best seconds are where its window is looked for first.

### 3. The shot list is data

The cut is a JSON file, not a timeline in an editing program. Each scene names its takes, each take its in-point, each
cut and each word its place on the music. A re-cut is one command, and two rules hold:

- **A take is used only if it is named.** A new take arriving in the folder changes nothing until the list names it,
  so a half-finished shoot cannot leak into a cut, and a take that was barred stays out.
- **A new cut goes under a new name.** Once someone has watched a cut it is never written over. The eighth cut sits
  beside the seven before it.

`tools/film/cut.py` builds a film from such a list; `tools/film/example/shots.json` is a small one.

### 4. The record is read from its signal

The tempo was measured from the file, never taken from the prompt the record was made from: the title track's prompt
asked for 92 beats a minute, and the record plays at 100.4. Beats were tracked, the bar lines refined to the attack of
each downbeat, and every bar given a loudness and a fingerprint of harmony and timbre. Comparing every bar with every
other shows the form without listening:

| Bars | 0-7 | 8-23 | 24-27 | 28-35 | 36-39 | 40-55 | 56-59 | 60-69 | 70-78 | 79-86 | 87-98 | 99-111 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Part | intro | verse 1 | pre-chorus | chorus 1 | post-chorus | verse 2 | pre-chorus | chorus 2, tag | bridge | instrumental | last chorus, tag | outro |

The released file carried its own timed lyric track, so every sung line's start was known to the hundredth of a
second and could be placed on its bar and beat. `tools/film/beats.py` does all of this.

### 5. Joins are scored, and an ear gets a list

The film is shorter than the record, so the record had to be cut. It was cut only on its own bar lines. How well bar B
can follow bar A is scored from the bar fingerprints: how like B is to what really follows A, and how like A is to what
really comes before B. The record's own bar-to-bar steps score 1.0; under 0.80 is treated as a guess. Every join is a
50 ms crossfade that ends just before the incoming bar's first hit, and nothing is stretched or pitched.

A score is where to listen, not a pass. Each join went to the person with what to listen for: a step in level (measured
over a second and over three seconds either side), a held note that might be clipped, a phrase that restarts in its
middle, the band changing under a voice. `tools/film/joins.py` scores, lists and builds the bed.

### 6. Cuts sit on beats; words sit on sung lines

Every cut was placed on a beat and checked to the millisecond; a scene's first frame is usually a downbeat. Words on
screen arrive with the line they belong to:

- the club's door at night, NOBODY KNOWS YOU. on screen while the line "They see the walk, they see the ring" is
  sung (frame 2 below);
- the whole island from the air on the first downbeat of the second chorus, 18 DISTRICTS. (frame 3);
- the dance battle on the first bar of the instrumental break (frame 5);
- the hill at dawn under "Every night, every night", and COMING IN 2027 landing on "It ain't easy, but it's mine".

A scene that shows a feature still being built carries a stamp, IN DEVELOPMENT, for as long as it is on screen
(frame 6). Nothing unfinished was hidden, and nothing was dressed up to look finished.

### 7. Every scene is checked as frames

After each run the film's frames were pulled out as labelled sheets: each scene's first, middle and last frame and both
sides of every cut; every frame of a changed scene; key frames at full size. The checks are made on those pictures:
everyone an adult and dressed, none of the game's on-screen lines that the film's rules bar, the words clear of faces,
hands and signs, no person walking through a wall, the cut on the action. `tools/film/sheets.py` makes the sheets.

Two more proofs came cheap and caught real faults:

- **Prove what did not change.** Three frames of every scene were hashed on every run; between two cuts, every scene
  that was not meant to change had to hash the same. A scene that moved by one frame shows up at once.
- **Decode the whole finished file.** A second render started while the first was still writing produced a film that
  played but carried broken frames. Since then: one render at a time, and a full decode of the finished file after
  every run, before anyone is told it exists.

### 8. A review page, and the faults named

Each cut went to the person who decides as one page: the film, a list of scenes that jumps the film to each one, what
changed since the last cut and why, the joins and what to listen for at each, the known faults with a button to each
moment, and the questions only that person can answer. A fault the editor knows about is on the page; the person is
never left to find it. `tools/film/review_page.py` builds the page from the cut's chapters and a notes file.

## What went wrong with the music, and what fixed it

The first four cuts ran three minutes, to one record with six joins. Then six scenes were added and the film needed
about half a minute more music. Three ways were tried.

**Stretching the one record by repeating bars did not work.** The fifth cut found its extra length by playing parts of
the record twice, sung lines among them: half a chorus came round again, and two bars of the bridge. A score says how
alike two bars are; it cannot say that a listener already heard these words a minute ago. A sung line heard a second
time is noticed at once, however clean the join.

**Adding other records did not work either.** The sixth cut kept the title track for the first two thirds and handed
over to two more of the game's records for the climb and the end. Each hand-over changed the tempo, the voice and the
level in one moment (a step of five loudness units at one of them, even after the beds were trimmed to match). A change
of record is a change of singer, and the film stopped being one piece.

**One record, with unsung bars added in whole blocks, worked.** The seventh cut went back to the title track alone. The
extra length came from the record's own groove: the intro's bars, which carry no voice, inserted whole between sections,
once between a chorus's last held note and the bridge, once before the lift into the last chorus, with two bars of the
instrumental heard a second time. The picture was trimmed to whole bars to fit, not the music stretched to fit the
picture. Seven joins in all, none under 0.80; no sung line repeated, split or put out of order; and from the lift to the
end the record runs unbroken to its own stop.

What the three attempts teach, in one line: find length in the record's unsung bars, at the joins the record already
has, and cut the picture to the music rather than the music to the picture.

## The last cut: fix the game, not the film

The seventh cut was nearly the film. Watching it, the person who decides saw two things wrong, and both were faults in
the game, not in the edit: a character seated at a table was sunk into the sofa with her glass held over her face, and
a patrol car stood in the street up to its sills, its wheels under the road. Neither was painted out or cut around.
Each went to a builder as a task (the seated pose leaned the body back into the cushions; a staged car kept the height
of the point it was first placed at when its stop was moved along a sloping street), each fix came back with
before-and-after stills, and the three shots were filmed again from the same places. The eighth cut is the seventh with
those three shots replaced in their own slots: the same music, sample for sample, and every other frame proved the same
by hash. A film made from the running game is also a test of the game, and what it finds is fixed where it lives.

## Smaller lessons

- **Measure the tempo.** The prompt's number was wrong by eight beats a minute; everything placed on it would have
  drifted.
- **Seek half a frame early.** Asking for a frame at a time that rounds up gives the next frame; labels on a sheet were
  one frame off until every grab asked for half a frame before.
- **A placeholder keeps the film whole.** A take still to come is a dark card in the full-length run, so the film can
  be timed, cut on its beats and reviewed before the last take lands.
- **A scene earns its place with someone close to the lens doing the thing its words say.** A caption over an empty
  street promises something the picture does not show. An independent reviewer, who had not made the film and marked
  each cut from its frame sheets, was the first to mark such scenes down (`docs/the-scored-review.md`).
- **Encode for where it is going.** The finished file is checked as the platform will see it: constant frame rate,
  the colour standard tagged, the index at the front, and the loudness measured on the encoded sound (-14 LUFS, true
  peak under -1 dBTP; see `tools/audio/`).
- **Every cut gets a differences note.** Scene by scene: what changed, what now reads worse, and what needs a ruling.
  It is the first thing the person reads, before the film.

## The frames

Six frames from the finished film are in `docs/commercial-frames/`. Unlike the rest of this folder they are **not**
under the content licence: they show the game, and the game is not open (all rights reserved; see that folder's
README). The game is in development, coming in 2027.
