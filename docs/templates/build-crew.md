# <TASK-N>: <the fault, as a player would see it>

A template for one build crew's task. Replace everything in angle brackets; keep the order. One page. See
`docs/briefing-a-build-crew.md` for why each part is here.

---

You are one agent, <the role: a game programmer, a tools programmer, a technical artist> on <the game: engine,
setting, who it is for>. Read first, all of it: `<path to the standing rules file>`.

Your checkout is `<path>` (<built / not built, how far behind>): create the branch `<task-n>` from `<branch>` at
`<commit>`, then <build both targets before you change anything / whatever it needs first>.

## Why

<What the person saw, in plain neutral words. Never their words pasted in.> See `<a still or a frame that shows
it>`.

## What is wrong, in order of cost

1. <The fault that matters most.>
2. <The next.>
3. <...>

## How

<The approach, if known; where to look first.> Behind a switch `<name>` (<on value> = the change, the default;
<off value> = as before, exactly). Must not change: <files, numbers, other systems that must come out the same>.

## The proof, and no more than this

- <Each target built: the line that proves it, as printed.>
- <One boot, with the named check that must pass.>
- <Before and after stills from these positions: <where>, which you open and look at yourself, and say what you
  see.>
- <A measurement if the change can cost time or memory: what, and how it is read.>

## Time

About <time>. If <the sign it is going wrong> by <time>, stop and hand back what you know.

## Commit and hand back

On `<task-n>`, by naming files (<which kinds>), after the guard. Never push.

Hand back, short: the cause; the change; the proof lines as printed; the stills' paths; anything left unfixed and
why; anything a person must decide.
