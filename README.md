# paegamedev

Tooling, agent workflow and prompt craft from the making of the game *Pimpin' Ain't Easy*, shared as working
examples for other game developers.

We build the game in the open and publish the tooling behind it. The game itself is not open source: its
gameplay code, content and art stay private. What is here is the machinery around it: how a team of AI agents
shares one Unreal editor on one machine, how a task board stays honest, how a soundtrack is measured, how a
record sleeve is prompted. Each piece is taken from the project as it is used, with the project's own paths and
names replaced by arguments, and comes with a README that says what it does not do.

The devlogs show the game; this repo shows how it is made.

## What is here

| Folder | What | Licence |
|---|---|---|
| `tools/unreal-agent/` | many agents, one editor, one machine: the editor lock, the build check, the headless flags, the editor's state, the relaunch | MIT |
| `tools/trello/` | a Trello board kept as the picture of a markdown task table, with a guard that refuses credentials; a dry-run-first catch-up runner | MIT |
| `tools/audio/` | loudness (LUFS, true peak) and tempo measurement for a game soundtrack, and the method | MIT |
| `tools/review/` | a review page and its stills packed into one HTML file a reviewer opens on a phone | MIT |
| `tools/public-guard/` | the check this repo runs on itself before every commit | MIT |
| `prompts/sleeves/` | two published singles' sleeve prompts, and the rule behind them: a predicament, not a portrait | CC BY 4.0 |
| `prompts/music/` | five published singles' style prompts and lyrics, and how the prompts are built | CC BY 4.0 |
| `docs/` | the workflow: one editor and many agents, the team board, the verifier's note, measure never assume | CC BY 4.0 |

## Running the tools

Python 3.8 or newer. Most scripts need only the standard library; `tools/audio/` needs numpy, and
`tools/review/` uses Pillow when it is there. Paths come from arguments or two environment variables:

| Variable | Means | Default |
|---|---|---|
| `PAE_PROJECT` | the Unreal project folder (the main checkout, when you use worktrees) | the git checkout you are in |
| `UE_ROOT` | the Unreal Engine root | the Epic launcher's install folder for 5.8 |

Every script answers `--help`. The ones that would change something have a dry run.

## Licences

Code under `tools/` is MIT (`LICENSE`). Text under `prompts/` and `docs/` is CC BY 4.0 (`LICENSE-CONTENT`),
the song lyrics included: cover them, sample them, write the next verse, with attribution. The licences cover the
files in this repository and nothing else: the game, its source and content, the released recordings and the
names of the game, the label and the artists are not licensed here.

## Before every commit

```sh
python tools/public-guard/guard.py --staged .
```

It prints nothing when the tree is clean. See `tools/public-guard/README.md`.
