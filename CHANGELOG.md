# Changelog

One entry a drop: what was added and why it is useful.

## Drop 2, 6 Dec 2026

The repo brought up to date before it goes public, and three things a stranger arriving from the game's commercial
would want: how the film was cut, how the game's wiki is made, and a few pages of that wiki.

- **`tools/wiki/`**: `build.py` (a game's wiki built whole, every time, from an outline, researchers' fact files,
  page notes and a list of picked stills; statuses roll up; pictures resized and renamed), `import_facts.py` (fact
  files copied in through wording rules, a forbidden word stopping the file), `pictures.py` (numbered contact sheets,
  picking by id, finding the frames on a review sheet), a made-up four-page example with pictures drawn by a script,
  and templates for the research, pictures and update passes. Useful to anyone whose project has outgrown memory.
- **`tools/film/`**: a beat and bar reader, a join scorer and bed builder, a cut built from a JSON shot list with
  ffmpeg, frame sheets and a seeking review page, with an example generated from test patterns and a click track.
  Useful to anyone cutting a film to music with tools that cannot listen.
- **`tools/unreal-agent/`**: `rig_slot.py` (a fixed number of engine slots for the whole machine, first come first
  served, a reading that can take the machine alone), `watchdog.py` (exits with one line when the agents' folders
  go quiet, which is what wakes a coordinator), `build_check.py --slot` (a build holds a slot like an engine), and
  the engine's default root taken from `%ProgramFiles%` instead of a drive letter.
- **`tools/public-guard/`**: new shapes (any drive path, MSYS and WSL drive paths, UNC shares, this repo's name
  under another account, bare agent ids), a staged path git would ignore, `--expect` (the staged set must be the
  named files) and `--history` (every line ever added and every commit message). File names are judged relative to
  the folder scanned.
- **`docs/`**: the wiki loop, how the commercial was made (and the three ways of finding more music, two of which
  failed), the scored review, briefing a build crew, two branches (where work lands and the branch you can always
  play), the engine slots and the watchdog in the editor notes, and a seventh story in measure never assume (frame
  times taken with the clock stopped). `docs/templates/` holds the reviewer's, the build crew's and the standing
  rules' templates.
- **`wiki-sample/`** and **`docs/commercial-frames/`**: 24 pages of the developers' wiki with 43 stills, and six
  frames of the commercial. Both show the game and are all rights reserved, not under the repo's licences.
- **`README.md`**: where the game is, the index brought to today, the two exceptions to the licences.

## Between drops, 31 Oct 2026

- **`README.md`**: a system diagram of how the agents share one editor (builders in worktrees, headless
  runners with the two `-ini` overrides, the editor lane and its advisory lock, the coordinator's merge,
  rebuild and relaunch, and the recovery after an agent is stopped), with a reading of it. Useful as the
  one-page map of `tools/unreal-agent/` before the longer `docs/one-editor-many-agents.md`.

## Drop 1, 28 Oct 2026

The first drop: the agent workflow around one Unreal editor, the soundtrack's measurement, and the prompt craft
behind the published singles.

- **`tools/unreal-agent/`**: `editor_lock.py` (one editor, one holder at a time, a ticket queue on disk shared by
  every worktree), `build_check.py` (a compile check that prints one testable line, `BUILD_EXIT=<rc>`, and waits
  out a colliding build), `headless_flags.py` (the two `-ini:` overrides that keep a headless boot from opening
  a second MCP server or Python listener beside the editor), `editor_state.py` (what is running: editor,
  headless boots, builds, Live Coding, Play from the log), `relaunch.py` (quit and relaunch with Live Coding
  off, so builds in other checkouts are not refused). Useful to anyone running several agents against one
  editor.
- **`tools/trello/`**: `trello_agent.py` (a board kept as the picture of a markdown task table, with a guard that
  refuses credential shapes and configured patterns before anything is sent), its example config and task
  table, and `runner_example.py` (a catch-up run that is dry until told to send).
- **`tools/audio/`**: `measure_loudness.py` (integrated LUFS after BS.1770-4, 4x true peak, and the straight gain
  to a target under a true-peak ceiling) and `measure_tempo.py` (the tempo a record really plays at), with the
  method: -14 LUFS, at or under -1.5 dBTP, no limiter; tempo measured, not taken from the prompt.
- **`tools/review/`**: `make_single_file.py`, a review page and its stills as one offline HTML file.
- **`tools/public-guard/`**: `guard.py`, the scan this repo runs on itself before every commit.
- **`prompts/sleeves/`**: the sleeve prompts of *Lord, the Rent* and *First Class*, and the predicament rule.
- **`prompts/music/`**: style prompts, excluded styles and lyrics of five published singles, with their
  measured tempos, and how the prompts are built.
- **`docs/`**: one editor and many agents; the team board; the verifier's note, with a made-up example;
  measure, never assume.
