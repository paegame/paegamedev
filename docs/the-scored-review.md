# The scored review

How a piece of the game's look is judged done: an independent reviewer who did not build it scores it out of ten
against a written rubric, the builder fixes what the reviewer names, the same rubric scores it again, and it is
done at eight. The template is `docs/templates/reviewer.md`.

## Why a score at all

Agents that build a thing are poor judges of it. A builder knows what it meant to make, and reads its own stills
through that. Asked "is it good?", it says yes with reasons. A person can judge, but a person's time is the
scarcest thing in the project, and "looks fine" from a tired person at midnight is not a standard either.

A score out of ten against a written rubric, from someone who did not build the thing, gives three things a "looks
fine" does not: a bar that is the same on Tuesday as on Friday, a list of what to fix in order of cost, and a way to
see whether a round of fixes moved anything.

## The loop

1. **The builder finishes** and leaves stills of the running game from fixed positions, named for the place and
   the hour, plus a plain description of what the thing is meant to do.
2. **The reviewer reads only the stills** (and the plain description, where behaviour is judged) and answers in a
   fixed form: a score; what works; every fault, worst first, each marked **MUST**, **SHOULD** or **NICE**, each
   with the still and where in it, and a one-line fix; the three changes that would raise the score most; and the
   standing checks (anyone who reads as a child, anything sexual, a real brand, a banned word on screen).
3. **The builder fixes the MUSTs first**, then the SHOULDs it can, and takes the same stills again from the same
   positions, under the same names.
4. **The same rubric scores the new stills.** Round two and after start with the last round's faults, one by one:
   fixed, partly fixed, not fixed, each with the still that shows it.
5. **Done at eight.** The thing ships at an 8 of 10, in the fewest rounds that get there. If a round does not
   move the score, stop and decide; do not run a fourth round hoping.

## What the reviewer is told, and what it is not

| Told | Not told |
|---|---|
| the rubric, word for word, every round | who built it, or how hard it was |
| the thing named, in a sentence or two | the builder's account of what it fixed |
| the list of still files, all of which it must open | the builder's own verdict or score |
| the standing rules the project never bends | the last round's score (in a later round it gets the last round's faults, not its number) |
| the answer form | anything to read but the stills and, if behaviour is judged, the plain description |

The reviewer may open only the files listed, and may not search, run anything or read the code. It judges what a
player would see.

## Three reviewers, the middle score

One reviewer's score can move by half a point or more between two runs on the same stills. So each round gets three
reviewers working apart, and the score that counts is the middle of the three: one harsh or generous reading cannot
pass or fail the work on its own. Their fault lists are merged, a fault named by two or three going to the top.

## Why a smaller model reviews and a larger one builds

Building is long and wide: reading code, changing several systems, keeping a dozen constraints at once, checking
the result. That is work for the strongest model you have. Reviewing is narrow: look at thirty pictures, hold one
rubric in mind, write down what is wrong and where. A smaller model does that well, does it three times a round
for the cost of one larger run, and is less likely to share the builder's blind spots than the builder's own model
reading its own work. The costly part of a review is the pictures, not the thinking; keep the stills to the ones
that show the thing.

## What went wrong before each rule

- **A reviewer handed the builder's hypothesis confirms it.** Sent the builder's own account of what it fixed, a
  reviewer looks where it is pointed, finds the fix, and passes over what went wrong beside it. Now it gets the work
  and the rubric, never the conclusions.
- **Scores drift up while the stills do not change.** A reviewer that sees its earlier score and the builder's list
  of fixes tends to score higher each round, with the same faults still in the pictures. Now a later round gets the
  earlier faults to check one by one against the new stills, not the earlier number, and a score that rises with no
  fault marked fixed is sent back.
- **Rounds cost three reviews of thirty pictures each.** A look that hovers near seven can eat round after round.
  So the cap is two rounds unless a score reaches 7.5; past the cap, a person decides whether to accept it, change
  the brief, or set the work aside.
- **A fault without a place cannot be fixed.** "The lighting is off" gives the builder nothing. Every fault names
  its still and where in it, and comes with a fix in one line.
- **Deliberate choices are not faults.** The brief lists what was chosen on purpose and what is scheduled for later
  (an animation not yet made, sound not yet recorded), and those are not counted against the score.

## A made-up example

> **The bakery on Mill Street, round 1: 6.5 / 10** (the middle of 6.0, 6.5, 7.5)
>
> **Works:** the striped awning and the lettered window read as 1976 at a glance (`bakery-front-13.jpg`); the
> bread shelves are full and varied (`bakery-room-13.jpg`).
>
> **Faults, worst first**
> 1. MUST. `bakery-front-22.jpg`, the door: the room behind the door is lit but the shop window beside it is black,
>    so the shop looks shut and open at once. Fix: light the window bay from the same room.
> 2. MUST. `bakery-room-13.jpg`, centre: the baker stands with his legs inside the counter. Fix: move his mark 30 cm
>    back.
> 3. SHOULD. `bakery-front-13.jpg`, top left: the sign's last letter is cut by the gutter. Fix: shift the sign
>    right or shorten the word.
> 4. NICE. `bakery-room-22.jpg`: the cakes in the case are all one colour. Fix: two or three icings.
>
> **What would make it an 8:** the window lit at night, the baker out of the counter, the sign whole.

> **Round 2: 8.0 / 10** (7.5, 8.0, 8.5). Fault 1 fixed (`bakery-front-22.jpg`, the window lit, the room seen through
> it). Fault 2 fixed (`bakery-room-13.jpg`, his feet on the floor in front of the counter). Fault 3 not fixed (the
> last letter still cut). Fault 4 not fixed. **Done.** Fault 3 goes on the list for the next pass over the street.

## Small rules

- Same positions, same hours, same file names every round, so a fault can be checked one picture against one
  picture.
- Half points are allowed; nothing finer. A 7.25 is a reviewer pretending to a precision it does not have.
- A still the reviewer cannot judge (too dark, the thing out of frame) is a fault of the stills, not a pass.
- The score goes in the merge note with the round count, so the history of a look is in the history of the code.
