# Several agents, one markdown board

A small team of agents (and the people they work for) can share work through one markdown file: a table of
tasks, one row each, in the repo. No server, no permissions model, nothing to keep in sync but a file under
version control. A Trello board can mirror it for people who prefer cards (`tools/trello/`), but the file is the
instruction and the board is only its picture.

## A row is a complete instruction

```text
| # | Agent | Task | State |
|---|---|---|---|
| A7 | builder | Add the rain shader to the market street. Two passes, the second for puddles; under 0.5 ms at 1440p. Note the cost in the merge message. | ready |
```

The test for a row: an agent that has never seen the conversation that produced it can do the task from the row
alone. It names the place, the result, the limit and where the outcome is written. "See the chat" is not an
instruction; neither is a row that needs a second row to make sense.

## Self-serve pickup

Nobody hands out tasks one by one. The lead tells an agent to pick up its next task, and the agent:

1. reads the table top to bottom and takes **its own first row marked `ready`** (its name in the Agent column);
2. marks it `taken (<agent>, <time>)` and commits that one change, so two agents never take the same row;
3. does the task;
4. writes the outcome where the row says, and sets the state: `done`, `waiting on <what>`, or `blocked: <why>`.

A row that waits on another names it (`waiting on A2`). Order in the table is priority; moving a row up is how
priority changes.

## Lanes

Each agent writes only in its own folder (and the table). An agent that needs something from another lane adds
a row for that lane's agent instead of doing it. This keeps two agents from editing the same file at once and
keeps every change traceable to the row that asked for it.

## What never goes on the board

- No credential of any kind, and nothing your `.gitignore` keeps out of the repo. The board is a file other
  people read; the Trello mirror refuses credential shapes before it sends anything.
- No private matters: money, contracts, people's personal details. They live wherever your team keeps private
  things, never in a file every agent reads.
- No long history. A finished row says `done` and where the outcome is; the story of how it got done belongs in
  the commit messages.

## Why markdown

Agents read and write it natively, diffs show exactly who changed what, and it survives every tool change. The
cost is that nothing enforces the rules: a row with no state or two agents in one row is caught by whoever reads
the table next, so keep it short enough to read in one screen and archive finished rows.
