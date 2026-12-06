# unreal-agent: many agents, one editor, one machine

## The problem

Several AI agents work on one Unreal project at once: some write C++ in their own git worktrees, one drives
the editor (Play, captures, imports), one runs headless checks. They share one machine, one engine install and
one editor window. Without rules they collide in ways that fail quietly: two agents start Play in the same
editor, a build is refused because a running editor holds a Live Coding mutex, a headless boot opens a second
MCP server on the editor's port and answers the calls meant for the editor.

## The approach

Seven small scripts, each answering one question with one line a shell chain can test.

| Script | Question | Prints | Exit |
|---|---|---|---|
| `editor_lock.py` | may I use the editor now? | `EDITOR_LOCK acquired by <name>` or `EDITOR_LOCK busy: held by ...` | 0 got it, 2 busy (call again), 64 usage |
| `build_check.py` | does this checkout compile? | `BUILD_EXIT=<rc>  <target>  (log: ...)` and the log's error lines | the build's own |
| `headless_flags.py` | how do I boot headless without stealing the editor's lane? | the two `-ini:` overrides | 0 |
| `editor_state.py` | what is running right now? | editor, headless boots, builds, Live Coding, crash reporters, Play (from the log) | 0 |
| `relaunch.py` | give me a fresh editor that does not block builds | `LAUNCHED`, or `MCP_UP port N after ~Ns` with `--wait-mcp` | 0, 3 timeout, 4 port taken |
| `rig_slot.py` | may I start an engine or a build on this machine now? | `RIG_SLOT held by <name>: slotN.lock`, then the command's own output | the command's own |
| `watchdog.py` | have the agents gone quiet? | nothing while they work; `STALL <day> <time>: ...` when nothing has changed for 45 minutes | 0 |

The lock is first come, first served, with a ticket queue on disk: an agent calls `acquire`, waits up to nine
minutes inside the call (so a tool call with a ten-minute ceiling never dies inside it), and calls again if it
was told `busy`; its place in the queue is kept. A waiter that stops calling for twenty minutes loses its place,
so a crashed agent cannot hold the queue. Only the holder's own name releases the lock; `break` exists for the
coordinator when a holder died mid-session.

The editor lock guards one window; the engine slots guard the machine. Every headless boot, editor session and
build takes one of a fixed number of slots (two on a 32 GB machine) and gives it back when it ends, so no number
of agents can start a third engine at once. A slot is a file only one process can create, waiters queue first
come first served, and a frame-time reading can take the machine alone. `rig_slot.py`'s header tells the failure
behind each of its parts.

`watchdog.py` is for the coordinator: started as a background task, it exits with one line when no file under the
agents' folders has changed for 45 minutes, and that exit is what wakes the coordinator. A session that pauses as
a whole cannot notice its own silence from inside.

## How to run it

```sh
export PAE_PROJECT=/path/to/your/project        # the main checkout (worktrees share its lock)
export UE_ROOT="/path/to/UE_5.x"                 # the engine root

python editor_lock.py acquire builder-1          # 0: yours; 2: busy, call again
python build_check.py && python build_check.py "" MyGame     # editor target, then the game target
python relaunch.py --wait-mcp                    # quit, relaunch without Live Coding, wait for MCP
python editor_state.py                           # what is up
python editor_lock.py release builder-1

python build_check.py --slot builder-1-build     # the same build, holding an engine slot while it runs
python rig_slot.py run checker-2 -- <your headless boot command>   # any engine, inside a slot
python rig_slot.py status                        # who holds which slot, who waits
python watchdog.py Saved/builder-1 Saved/checker-2 Saved/rig &     # the coordinator's stall alarm
```

The slots live in `<main checkout>/Saved/rig` (or `$RIG_SLOT_DIR`, to share them across projects); write the
number of slots into its `slots.txt`. From Python, `rig_slot.acquire(name)` and `rig_slot.release(slot)` do the
same as `run`.

A chain tests the printed line, not the words around it: `python build_check.py | grep -q "BUILD_EXIT=0 "`.
`build_check.py --dry-run` and `relaunch.py --dry-run` print what they would run and change nothing.

Every script takes its paths from arguments or the two environment variables, with these defaults:
`PAE_PROJECT` falls back to the git checkout you are in (the main checkout, for the lock), `UE_ROOT` to the Epic
launcher's install folder for 5.8. Change the version in the default, or set the variable.

## What it does not do

- It does not drive the editor. The MCP calls, the captures and the console commands are your agent's; this is
  only the traffic control around them.
- The lock is advisory. An agent that never calls it is not stopped; the rule is in the agents' instructions.
- `editor_state.py` reads Play from the editor log, a heuristic. Run inside the editor's Python for the truth.
- `relaunch.py` does not save your packages by itself: pass `--save-hook` with whatever saves them in your setup,
  or a dirty level will raise a save dialog and the quit will fall to the 90-second kill.
- Nothing here writes into the engine install; `build_check.py` refuses a project root inside it.
- The slots are advisory like the lock: an engine started outside them is only caught by the memory and
  process-count reads at the moment the next slot is taken. The slots do not know how much memory your engine
  needs; size `slots.txt` and `RIG_MIN_FREE_GB` to your machine.
- `watchdog.py` cannot restart anything. It only notices silence; what to do about it is the coordinator's.

See `docs/one-editor-many-agents.md` for the lane, the lock and what broke before each rule existed, and
`docs/two-branch-flow.md` for how merged work reaches the playable branch.
