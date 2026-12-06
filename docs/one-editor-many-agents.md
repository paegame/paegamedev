# One editor, many agents

How several AI agents share one Unreal project on one machine without stepping on each other: who may touch
the editor, how the others build and test beside it, and the failures that each rule came from. The scripts
are in `tools/unreal-agent/`.

## The roles

- **Builders** write code in their own git worktrees and compile with `build_check.py`. They never open the
  editor.
- **One editor-lane agent at a time** drives the live editor: Play, captures, imports, console commands, a
  relaunch. It holds the editor lock for the whole session.
- **Headless runners** boot the project without a window (`-game -nullrhi`, or a commandlet) to run checks that
  need the game's world but not a screen. They run beside the editor, never in it.
- **A coordinator** merges, rebuilds the main checkout, hands the lock on, and breaks a lock whose holder died.

## The lane and the lock

The editor is one resource with one queue. An agent that wants it calls
`editor_lock.py acquire <name>`; it gets the lock or is told who holds it and for how long, and calls again. The
lock is a directory on disk (creating a directory is atomic), under the main checkout's `Saved/`, so every
worktree sees the same lock. Holding it means nobody else starts or stops Play, relaunches, imports or
captures. The holder stops Play and leaves the level clean before it releases.

An agent stopped mid-session by its harness leaves the lock held. So after any stop, the coordinator runs
`editor_lock.py status` and `editor_state.py` before handing the editor to anyone, and breaks the lock with a
reason only when the holder is known to be gone.

## Headless beside the editor

A headless boot reads the same project settings as the editor. Two of those settings start listeners, and a
second listener on a machine where agents talk to the editor over the network is a trap:

- **The MCP server.** If the project auto-starts the engine's MCP server, a `-game` boot of `UnrealEditor-Cmd`
  starts one too, on the same port. The agent's calls meant for the editor are then answered by the headless
  process: a different world, plausible answers, nothing in either log. The fix is one `-ini:` override on the
  headless command line that turns the auto-start off for that process (`headless_flags.NO_MCP`).
- **Python remote execution.** A second process joining the editor's discovery group lets a tool pick the wrong
  one. Same fix, `headless_flags.NO_REMOTE`.

Every script that boots the project without a window carries both flags. Keeping the rule to "always both"
rather than "it depends on the boot type" is what keeps it followed.

## Builds beside the editor

- **Live Coding blocks builds.** A running editor's Live Coding session holds a mutex named for the engine's
  shared editor executable, and UnrealBuildTool then refuses every Editor-target build of that engine, from any
  checkout, while it is held. When builds happen in worktrees and nobody hot-reloads, launch the editor with
  Live Coding off: `-NoLiveCoding` and, because the flag alone still started the Live Coding console on 5.8, the
  `-ini:` line that disables it (`relaunch.py` does both).
- **Two builds collide** on UnrealBuildTool's own mutex. `build_check.py` waits and retries instead of failing.
- **Build both targets.** The editor target compiling says nothing about the game target: an editor-only call
  outside `#if WITH_EDITOR` builds for one and fails for the other.
- **The main checkout's editor build runs with the editor closed**: a running editor holds its own module files.
  Close, build, relaunch is the coordinator's loop after a merge.
- **A chain tests the line, not the mood**: `BUILD_EXIT=0` is the pass. A wall of log scrolling past is not.

## Engine slots: the machine, not just the window

The lock keeps two agents out of one editor. It does nothing about memory. Headless runners and builders start
engines and compilers of their own, and each one is several gigabytes. Agents that each checked "is there room for
one more?" and then started an engine passed the same check in the same minute, and the machine ran out of memory.

The fix is a fixed number of slots for the whole machine (`tools/unreal-agent/rig_slot.py`): every engine, every
editor session and every build holds one while it runs. A slot is a file only one process can create, so two
agents can never both take the last one. Waiters queue first come, first served. A reading of frame times takes
every slot, because another agent's rendering engine on the same graphics card spoils it.

## When everything goes quiet

The coordinator only runs when something wakes it. If the whole session pauses, every agent stops at once and
none of them can notice. A watchdog started as a background task (`tools/unreal-agent/watchdog.py`) exits when no
file under the agents' folders has changed for 45 minutes, and its exit is the wake-up.

## Play needs the window

An editor that is not the foreground window throttles itself (the editor's background CPU setting) and Play
runs at a few frames a second, which makes any timing check meaningless. So an editor-lane session takes the
foreground, and on a machine a person also uses, that is a collision: warn before the session, and expect a
stray key press to end Play. Treat an unexpected end of Play as "measure again", not as a result.

## Small rules that saved hours

- Chain a console command with a quit (`<command>, quit`) when a command has no exit of its own, or a scripted
  run waits forever.
- Assets are imported with Play stopped, in a fresh session: an asset the session already loaded can keep its
  old geometry through a re-import that reports success.
- Ask the editor what state it is in before launching anything at it (`editor_state.py`), especially after an
  agent was stopped.
- Every script writes under the checkout it is given and nowhere under the engine install.
