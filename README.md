# paegamedev

Tooling, agent workflow and prompt craft from the making of the game *Pimpin' Ain't Easy*, shared as working
examples for other game developers.

We build the game in the open and publish the tooling behind it. The game itself is not open source: its
gameplay code, content and art stay private. What is here is the machinery around it: how a team of AI agents
shares one Unreal editor on one machine, how a task board stays honest, how a soundtrack is measured, how a
record sleeve is prompted. Each piece is taken from the project as it is used, with the project's own paths and
names replaced by arguments, and comes with a README that says what it does not do.

The devlogs show the game; this repo shows how it is made.

## Where the game is

A single-player game for adults, made in Unreal Engine 5.8 and set in an invented American city in 1976. It is in
development, coming in 2027. If you came here from the game's commercial: the film was cut by the tools in
`tools/film/` (the story is in `docs/how-the-commercial-was-made.md`), and `wiki-sample/` holds a few pages of the
developers' own wiki about the game, built by `tools/wiki/`. Open `wiki-sample/index.html` to read them.

## How the agents share one editor

The picture the tools in `tools/unreal-agent/` are built around. Several agents work on one Unreal project on
one machine: builders compile in their own git worktrees, headless runners boot the project without a window to
run checks, one agent at a time drives the live editor, and a coordinator merges, rebuilds and hands the editor
on. The rules are in `docs/one-editor-many-agents.md`, with the failure each one came from.

```mermaid
flowchart TB
    subgraph builders["Builders (one git worktree each)"]
        B1["builder A<br/>worktree, branch"]
        B2["builder B<br/>worktree, branch"]
        BC["build_check.py<br/>both targets, prints BUILD_EXIT=rc<br/>waits out a colliding build"]
        B1 --> BC
        B2 --> BC
    end

    subgraph headless["Headless runners (beside the editor, never in it)"]
        HR["UnrealEditor-Cmd -game -nullrhi<br/>+ headless_flags: NO_MCP, NO_REMOTE<br/>-abslog to the runner's own log"]
        V["one verdict line per check<br/>(the chain greps the line, not the log)"]
        HR --> V
    end

    subgraph lane["The editor lane (one holder at a time)"]
        LOCK["editor_lock.py<br/>a directory under the main checkout's Saved/<br/>advisory, ticket queue, break with a reason"]
        ED["the one live editor<br/>launched with Live Coding off<br/>MCP server on its port"]
        EA["editor-lane agent<br/>Play, captures, imports, console commands"]
        EA -- "acquire name" --> LOCK
        LOCK -- "acquired / busy: held by ..." --> EA
        EA -- "drives over MCP" --> ED
    end

    subgraph coord["Coordinator"]
        M["merge the builder's branch to main<br/>rebuild the main checkout, editor closed"]
        ST["editor_state.py<br/>editor, headless boots, builds,<br/>Live Coding, Play from the log"]
        RL["relaunch.py<br/>quit, relaunch with -NoLiveCoding and its -ini line,<br/>--wait-mcp until the port answers"]
        M --> RL
        ST -. "after any agent stops:<br/>status, then break the lock<br/>only when the holder is gone" .-> LOCK
    end

    BC -- "BUILD_EXIT=0 on both targets" --> M
    RL --> ED
    HR -. "same project settings as the editor;<br/>the two -ini overrides keep it off<br/>the editor's MCP port and Python group" .-> ED
    ED -. "Live Coding off, so UnrealBuildTool<br/>accepts builds from every worktree" .-> BC
```

Reading the picture: the editor is one resource with one queue, and everything else is arranged so it can keep
running. Builders never open it; they compile in worktrees and test for the one line `BUILD_EXIT=0`. Headless
runners read the same project settings the editor does, so each boot carries the two overrides that stop it
opening a second MCP server or Python listener on the editor's ports (`headless_flags.py`); without them, calls
meant for the editor are answered by the wrong process with plausible results. The lock is a directory under
the main checkout, so every worktree sees the same one; it is advisory, and the rule lives in the agents'
instructions. After any agent is stopped by its harness, the coordinator asks what is running
(`editor_state.py`) and who holds the lock before anyone touches the editor, and breaks a lock only when its
holder is known to be gone. A relaunch (`relaunch.py`) always turns Live Coding off, because a running editor's
Live Coding session holds a mutex that makes UnrealBuildTool refuse every editor-target build on the machine.

## What is here

| Folder | What | Licence |
|---|---|---|
| `tools/unreal-agent/` | many agents, one editor, one machine: the editor lock, the build check, the headless flags, the editor's state, the relaunch, the machine's engine slots, the stall watchdog | MIT |
| `tools/wiki/` | a game's wiki built whole from an outline, researchers' fact files, page notes and picked stills; a made-up example; task templates for the research, pictures and update passes | MIT |
| `tools/film/` | a film cut to a record by agents that cannot hear or watch: the beat and bar reader, the join scorer, a cut from a shot list held as data, frame sheets, a review page; a generated example | MIT |
| `tools/trello/` | a Trello board kept as the picture of a markdown task table, with a guard that refuses credentials; a dry-run-first catch-up runner | MIT |
| `tools/audio/` | loudness (LUFS, true peak) and tempo measurement for a game soundtrack, and the method | MIT |
| `tools/review/` | a review page and its stills packed into one HTML file a reviewer opens on a phone | MIT |
| `tools/public-guard/` | the check this repo runs on itself before every commit, and once over its whole history | MIT |
| `prompts/sleeves/` | two published singles' sleeve prompts, and the rule behind them: a predicament, not a portrait | CC BY 4.0 |
| `prompts/music/` | five published singles' style prompts and lyrics, and how the prompts are built | CC BY 4.0 |
| `docs/` | the workflow: one editor and many agents, two branches, the team board, the verifier's note, the scored review, briefing a build crew, measure never assume, the wiki, the commercial; `docs/templates/` holds the reviewer's, the build crew's and the standing rules' templates | CC BY 4.0 |
| `docs/commercial-frames/` | six frames of the game's commercial, illustrating the doc | all rights reserved |
| `wiki-sample/` | a few pages of the developers' own wiki about the game, built by `tools/wiki/` | all rights reserved |

## Running the tools

Python 3.8 or newer. Most scripts need only the standard library; `tools/audio/` and two of `tools/film/` need
numpy, `tools/film/` needs ffmpeg on the path, and `tools/review/` and `tools/wiki/` use Pillow when it is there.
`python -I` (the isolated mode the scripts are checked in) does not see packages installed with `pip install
--user`; use a virtual environment, or run without `-I`. Paths come from arguments or two environment variables:

| Variable | Means | Default |
|---|---|---|
| `PAE_PROJECT` | the Unreal project folder (the main checkout, when you use worktrees) | the git checkout you are in |
| `UE_ROOT` | the Unreal Engine root | the Epic launcher's install folder for 5.8 |

Every script answers `--help`. The ones that would change something have a dry run.

## Licences

Code under `tools/` is MIT (`LICENSE`). Text under `prompts/` and `docs/` is CC BY 4.0 (`LICENSE-CONTENT`),
the song lyrics included: cover them, sample them, write the next verse, with attribution. Two folders are the
exception: `wiki-sample/` and `docs/commercial-frames/` show the game itself, and their text and pictures are © the
developers, all rights reserved; look and link, do not copy. The licences cover the files in this repository and
nothing else: the game, its source and content, the released recordings and the names of the game, the label and
the artists are not licensed here.

## Before every commit

```sh
python tools/public-guard/guard.py . --staged --expect <the files you staged>
```

It prints nothing when the tree and the staged lines are clean and the staged set is exactly the files named. See
`tools/public-guard/README.md`.
