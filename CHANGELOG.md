# Changelog

One entry a drop: what was added and why it is useful.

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
