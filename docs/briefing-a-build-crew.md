# Briefing a build crew

How the coordinating agent writes the task for an agent that builds something (a crew), so that what comes back is
proof, not claims. The templates are `docs/templates/build-crew.md` and `docs/templates/standing-rules.md`.

## The problem

An agent told "fix the cruiser" comes back with "fixed": a paragraph about what it changed and why it should work.
Reading that tells you what it intended. It does not tell you the game builds, boots, or looks different. And a
crew left to decide its own proof either proves too little ("it compiled") or spends an hour on checks nobody
needed.

## The shape

A brief is one page, in this order. Each part answers a question the crew would otherwise guess at.

1. **A title that names the fault**, not the task: "the patrol car at an arrest sits in the street with no wheels",
   not "cruiser fix".
2. **Who the crew is and what to read first**: one line of role, and the standing rules file (below), read whole.
3. **Where it works**: the checkout, the branch to create and from which commit, whether that checkout is already
   built.
4. **Why**: what the person saw, in plain neutral words, and a still or a frame that shows it. Never the person's
   own words pasted in; say what they saw.
5. **What is wrong, in order of cost**: the faults as a numbered list, the one that matters most first, so a crew
   that runs out of time has fixed the right thing.
6. **How**: the approach if you know it; **behind a switch** (a console variable or setting whose default turns the
   change on and whose other value gives back the old behaviour exactly); and **what must not change** (the files,
   the numbers, the other systems that must come out the same).
7. **The proof, and no more than this**: the build line for each target, one boot, the named check that must pass,
   and before-and-after stills **the crew has looked at itself**, from named positions. Saying "no more than this"
   matters: it stops a crew proving everything it can think of.
8. **A time box**: about how long it should take, and what to do if it runs over (stop and hand back what is
   known).
9. **How to commit**: on the branch, by naming files, never "add everything"; the guard run first.
10. **What the hand-back holds**, in a few lines: the cause, the change, the proof lines as printed, the stills'
    paths, anything left unfixed and why, anything a person must decide.

## The standing rules are a separate file

The rules that never change from one task to the next (the content rules of the game, how to build, where not to
write, which port and which processes are never touched, how to commit) live in one file every brief points to.
They are not repeated in each brief, for two reasons: a rule copied into forty briefs drifts in forty ways, and a
brief that is half boilerplate hides the half that matters. The brief carries only what is particular to the task.

## Why each part is there

- **Proof the crew has looked at itself.** A list of still files says nothing about what is in them; a crew can take
  stills by script and hand them back unopened, the fault still in the picture. So the brief says the crew looks at
  every still it hands back, and says what it sees.
- **Behind a switch.** A change that can be turned off can be merged before anyone has played it, compared on and
  off in the same build, and backed out in a second if it is wrong. The switch's other value must give the old
  behaviour exactly, not nearly.
- **What must not change.** A crew fixing one thing finds three more and fixes those too. The list of what must come
  out the same keeps the change reviewable, and the rest becomes the next task.
- **In order of cost.** Time boxes are real. The first item on the list is the one worth the whole task.
- **The hand-back is short.** The coordinator reads several of these at once. The proof lines as printed (`BUILD_EXIT=0`)
  are checkable; a paragraph of reassurance is not.
- **No person's words.** The crew needs to know what was seen, not how it was said. Paraphrase the fault plainly;
  link the still.

## A made-up example

> # BAKERY-1: the bakery's window is black at night while its door shows a lit room
>
> You are one agent, a game programmer on a game in Unreal 5, an invented town in 1976. Read first, all of it:
> `rules/standing.md`.
>
> Your checkout is `../town-work` (built two days ago): create the branch `bakery-1` from `next` at `4f2a9c1`, then
> build both targets before you change anything.
>
> ## Why
> On a night walk the shop on Mill Street read as shut and open at once: the room is lit through the door, the
> window beside it is black. See `stills/bakery-front-22.jpg`.
>
> ## What is wrong, in order
> 1. The window bay has no light from the room behind it at night.
> 2. The baker's mark puts his legs inside the counter (`stills/bakery-room-13.jpg`).
>
> ## How
> The window's room is probably a separate glass-only room that the night lighting skips; check that first. Behind a
> switch `town.Bakery.NightWindow` (1 = the fix, the default; 0 = as before, exactly). Must not change: any other
> shop's lighting, the night's frame time, the street's lamp count.
>
> ## The proof, and no more than this
> Both targets built (`BUILD_EXIT=0` twice); one boot with the shop check (`town.Shops check` ALL PASS); before and
> after stills of the front at 22:00 and the room at 13:00 from the positions in `stills/positions.json`, which you
> open and look at yourself; the night's frame time with the clock running, against the same reading before.
>
> ## Time
> About an hour. If the cause is not found in forty minutes, stop and hand back what you know.
>
> ## Commit and hand back
> On `bakery-1`, by naming files (source and the stills), after the guard. Hand back: the cause, the change, the proof
> lines as printed, the stills' paths, anything left, anything a person must decide.
