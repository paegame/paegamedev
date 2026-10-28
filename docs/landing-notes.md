# The verifier's note

When an agent's change lands, a second agent verifies it in the running game and writes a note. The builder
says what it did; the verifier says what is on the screen. The note is shaped so that the person deciding can
read the verdict in ten seconds, check any line against a picture, and find every question that needs them in
one place.

## The shape

1. **One line of verdict**: passed, passed with faults, or failed, and the one fact that decides it.
2. **The verdict table**: one row per thing the change promised, each with what was checked, how, the result and
   the capture that shows it. A row passes on a measurement or a capture, never on the builder's word.
3. **What was measured**, with the numbers: frame times, counts, distances, loudness. "Looks fine" is not a
   measurement.
4. **Faults found**, each with a way to see it again (where to stand, what to press) and its size.
5. **Needs a call**: the questions only a person can answer, each with the options and the captures beside
   them. Nothing here is decided by the verifier.
6. **Captures**: the list, named so a name says where and when (`market_corner2_2200_front.png`).

Rules that keep notes honest:

- The verifier measures the thing itself, not a proxy for it, and says how. A check that passed before the
  change as well as after it measured nothing.
- A check that could not be run is listed as not run, with why. It is never folded into a pass.
- Captures are taken in the running game, from fixed positions, so the next note can be compared one to one.
- The note is written for someone who did not see the session.

## A made-up example

> **Verification note: the rain shader on the market street (verifier-2, 14 Mar)**
>
> **Passed with one fault.** Both passes render at night and by day; the puddle pass costs 0.31 ms at 1440p,
> under the 0.5 ms limit. One fault: puddles draw on the bakery's awning (fault 1).
>
> | # | Promised | Checked how | Result | Capture |
> |---|---|---|---|---|
> | 1 | wet streets at night | Play, 22:00, the three marked corners | pass | `market_c1_2200.png`, `_c2_`, `_c3_` |
> | 2 | puddles in the gutters only | Play, 12:00, the same corners, top-down | pass at 2 of 3 corners: fault 1 | `market_c2_1200_top.png` |
> | 3 | under 0.5 ms | GPU profile, 600 frames, pass on and off | 0.31 ms | `profile_rain.txt` |
> | 4 | no change by day | A/B capture at 12:00, pass off and on | no visible change, mean pixel difference 0.4/255 | `market_c1_1200_ab.png` |
> | 5 | two cold boots without a hang | two boots from the title screen | not run: the second boot was skipped for time | |
>
> **Measured.** Puddle pass 0.31 ms mean, 0.44 ms worst of 600 frames; the whole frame 11.8 ms against 11.5
> before.
>
> **Faults.** 1: puddles draw on the bakery's awning, about 2 m above the street. Stand at corner 2, face north,
> 12:00. The mask reads the awning as ground; it is flat and at the street's slope.
>
> **Needs a call.** A: the puddles' colour at night, the blue (`c1_2200_blue.png`) or the sodium orange
> (`c1_2200_orange.png`)? B: keep the drip sound under the awnings, or cut it?
>
> **Captures.** 9 files in `captures/rain/`.

## Why the shape works

The builder cannot sign off its own work, and the verifier cannot decide matters of taste. The table keeps the
first honest and the "needs a call" list keeps the second out of the verdict. A note in this shape is also the
input to the next task: every fault becomes a row on the team board, written as a complete instruction.
