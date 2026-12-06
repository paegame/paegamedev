# Standing rules (template)

The rules every build task points to and none repeats. Replace everything in angle brackets with your project's
own. Keep it short enough to read whole before every task; when a rule changes, it changes here, once.

---

## The game's content

- <The content rules that never bend: who may appear, what may never be shown or written, the words the game uses
  and never uses.>
- <Names: invented only; no real brand, maker, product or person.>
- Anything unfinished that a still shows is labelled as in development, never hidden.

## Where you work

- Work only in your own checkout and branch. Never write to <the main checkout>, <the shared folders>, or anything
  outside your checkout but your own scratch folder `<path>/<your task>/`.
- Scripts you write for yourself live in your scratch folder, never beside the project's own tools.
- <Shared things never touched: a port, a process, a lock, a folder other agents read.>

## Building and running

- Build both targets after any code change, and read the build's own line (`BUILD_EXIT=0`), not the scroll of the
  log.
- Every headless boot carries <the flags that keep it off the live editor's lane>. Take <an engine slot> before
  any engine or build starts; give it back when it ends.
- <Frame-time or memory readings: taken how, for how long, with the clock running.>

## Proving

- A change goes behind a switch whose other value gives back the old behaviour exactly.
- You look at every still you hand back, and say what you see in it.
- A check that cannot fail proves nothing: run a new check once on a known-bad case.

## Committing

- By naming files; never "add everything". Run <the guard> on what is staged before every commit; a match aborts,
  and is fixed in the file.
- Never push, never change a remote, never rewrite history.

## Handing back

- Short. The proof lines as printed. The paths of what you made. What is left and why. What a person must decide.
