# unreal-agent: many agents, one editor, one machine

## The problem

Several AI agents work on one Unreal project at once: some write C++ in their own git worktrees, one drives
the editor (Play, captures, imports), one runs headless checks. They share one machine, one engine install and
one editor window. Without rules they collide in ways that fail quietly: two agents start Play in the same
editor, a build is refused because a running editor holds a Live Coding mutex, a headless boot opens a second
MCP server on the editor's port and answers the calls meant for the editor.

## The approach

Five small scripts, each answering one question with one line a shell chain can test.

| Script | Question | Prints | Exit |
|---|---|---|---|
| `editor_lock.py` | may I use the editor now? | `EDITOR_LOCK acquired by <name>` or `EDITOR_LOCK busy: held by ...` | 0 got it, 2 busy (call again), 64 usage |
| `build_check.py` | does this checkout compile? | `BUILD_EXIT=<rc>  <target>  (log: ...)` and the log's error lines | the build's own |
| `headless_flags.py` | how do I boot headless without stealing the editor's lane? | the two `-ini:` overrides | 0 |
| `editor_state.py` | what is running right now? | editor, headless boots, builds, Live Coding, crash reporters, Play (from the log) | 0 |
| `relaunch.py` | give me a fresh editor that does not block builds | `LAUNCHED`, or `MCP_UP port N after ~Ns` with `--wait-mcp` | 0, 3 timeout, 4 port taken |

The lock is first come, first served, with a ticket queue on disk: an agent calls `acquire`, waits up to nine
minutes inside the call (so a tool call with a ten-minute ceiling never dies inside it), and calls again if it
was told `busy`; its place in the queue is kept. A waiter that stops calling for twenty minutes loses its place,
so a crashed agent cannot hold the queue. Only the holder's own name releases the lock; `break` exists for the
coordinator when a holder died mid-session.

## How to run it

```sh
export PAE_PROJECT=/path/to/your/project        # the main checkout (worktrees share its lock)
export UE_ROOT="/path/to/UE_5.x"                 # the engine root

python editor_lock.py acquire builder-1          # 0: yours; 2: busy, call again
python build_check.py && python build_check.py "" MyGame     # editor target, then the game target
python relaunch.py --wait-mcp                    # quit, relaunch without Live Coding, wait for MCP
python editor_state.py                           # what is up
python editor_lock.py release builder-1
```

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

See `docs/one-editor-many-agents.md` for the lane, the lock and what broke before each rule existed.
