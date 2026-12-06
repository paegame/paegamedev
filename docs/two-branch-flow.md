# Two branches: where work lands, and the branch you can always play

Several agents merge work into one Unreal project every day. A person also plays the project, on the same
machine, whenever they have an hour. Those two needs pull against each other: merged work is often source code,
and source code is only real once both targets are rebuilt. A checkout whose files have moved on while its
compiled binaries have not is not safe to launch, and nothing about it looks wrong until it is launched.

So the project keeps two branches, each in its own checkout.

## The two branches

| Branch | Checkout | Who writes it | What is true of it |
|---|---|---|---|
| `next` | the integration checkout | every merge: builders' branches, notes, data | the newest work; it is never launched from this checkout, and nothing is built in it |
| `main` | the play checkout | only a fast-forward to `next`, with a rebuild | its binaries always match its files; it can be launched at any moment |

Builders branch from `next` and merge back into it. Before a builder starts, it takes `next` in, not `main`.
The integration checkout holds merges, file checks and the coordinator's own notes; it never runs a build, so a
merge can never leave it half-compiled, because nobody expects it to run.

## How `main` moves

`main` moves only all at once, and only like this:

1. **The person who plays says now is a good time.** Never while they are playing: a build in the play checkout
   needs the game and the editor closed.
2. **Fast-forward only**: `git -C <play checkout> merge --ff-only next`. Nothing is ever committed on `main`
   directly, so the fast-forward cannot fail for any reason but a mistake.
3. **At once, a rebuild and a boot** in the play checkout by one agent (we call it the lander): both targets built
   (`BUILD_EXIT=0` twice), the tools that prepare data run, one boot with the project's checks, and a frame
   reading with the game's clock running.
4. **The lander says "safe at <commit>"**, and the person is told which commit their build is.

If the rebuild fails, `main` is moved back to where it was; `next` keeps the work, and the fault becomes the next
task.

## Why it came to this

Before the split, merges went straight into the checkout the person played. One evening several merges landed
there, some of them source code, and the compiled game stayed at the commit before them. For hours the play
checkout held new data against old code. Nothing was launched in that time, so nothing broke; but had it been,
the result would have been a crash or, worse, a game that ran and quietly read its data wrong. The rebuild that
followed was clean. Every later source merge would have opened the same gap again, so the gap was closed for good:
the play checkout moves only with its rebuild.

## What it costs

- The person plays something a few hours or days behind the newest work. Say plainly what their build lacks, once,
  at a natural point, rather than offering a landing after every merge.
- Two checkouts take twice the disk. Git worktrees share one object store, so the cost is the working files and
  the build output, not the history.
- A builder must take `next` in before it starts, or it builds on old ground. Put that line in every builder's
  instructions.

## Small rules

- Commit the coordinator's own notes to `next` too; one history, one place to look.
- If the integration checkout is needed for something else, move `next` to another free checkout first; never
  leave the branch without a home.
- A lander's boot includes the frame reading with the clock live. Readings with the game's hour held still once
  hid a freeze every game minute (see `measure-never-assume.md`, story 7).
