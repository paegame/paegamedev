# trello: a board that mirrors a markdown task table, with a credential guard

## The problem

A team of agents works from a markdown table of tasks: one row per task, each row a complete instruction, an
agent picking up the first row marked ready. That works for agents and badly for people, who want a board they
can glance at. Keeping a Trello board by hand drifts within a day; letting agents post to it freely risks a
token or a private matter landing on a page other people can see.

## The approach

- The markdown table stays the instruction. The board is its picture, re-drawn by `sync` after every change.
- A card is found by its key (the text before ` · ` in its name), so a re-run updates cards in place.
- Every text sent goes through `guard()` first: credential shapes, the values in your credentials file, and the
  patterns you list under `"refuse"` in the config. A refusal sends nothing.
- Larger catch-ups are written as a short run script and read dry before they are sent (`runner_example.py`).

| File | What |
|---|---|
| `trello_agent.py` | `setup` (lists and labels), `sync` (the table to cards), `card`, `move`, `show` |
| `board.example.json` | the board's name, lists, labels, which agent wears which label, the table's path, refused patterns |
| `TASKS.example.md` | a made-up task table to try `sync --dry-run` on |
| `runner_example.py` | a dry-run-first catch-up: moves, comments, checklists, new cards, counts before and after |

## How to run it

```sh
cp board.example.json board.json                 # then edit: your board's name, lists, labels, table
python trello_agent.py sync --dry-run            # the plan, from the table; works with no credentials
export TRELLO_KEY=... TRELLO_TOKEN=...           # or a trello.env file beside board.json, kept out of git
python trello_agent.py setup                     # once: the lists and labels
python trello_agent.py sync                      # after every change to the table
python runner_example.py                         # a catch-up, dry; add --go to send it
```

Get a key and token from Trello's developer page for your own account. `board.json`, `board_ids.json` and any
`*.env` file belong in your `.gitignore`; this repo's ignores them.

The row format `sync` reads:

```text
| A7 | builder | Add the rain shader. Two passes, the second for puddles. | ready |
```

Key, agent, task, state. The card's title is the task's first sentence; its label comes from the agent (through
`agent_labels`); its list from the state: a done word goes to Done, `taken` to In progress, `ready` to Ready,
anything else to Waiting.

## What it does not do

- It never reads the board back into the table. One direction only: table to board.
- It does not delete cards. A row removed from the table leaves its card where it was.
- The guard catches shapes and known values. It is a net, not a proof: anything you would not paste into a
  public page does not belong in a card.
- With no credentials every command that would talk to Trello refuses and exits 2 before any request.
