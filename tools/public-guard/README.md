# public-guard: the check this repo runs on itself

## The problem

This repo is cut from a private development repo. Every file that comes over is a chance to carry something
that must stay private: a token in a comment, a home-folder path, an email address, a link to a private
board or chat, the name of an internal document, a number from a planning conversation. Reading every file
catches most of it; a script catches what tired eyes miss.

## The approach

`guard.py` scans a tree, and with `--staged` the lines a commit is about to add, for these categories:

| Category | Looks for |
|---|---|
| credential | `key=...`/`token: ...` assignments with a value, bearer tokens, OpenAI- and GitHub-style keys, AWS access key ids, Google API keys and OAuth shapes, Trello tokens, private key blocks, long base64-like runs; files that hold credentials by their nature (`.env`, client-secret JSON, `.pem`, `.key`) |
| business | money and company words a tooling repo has no reason to carry |
| rig | absolute home-folder paths, GPU driver versions, and this machine's own host name, user name and git identity |
| email | any address outside the `example.com` family |
| link | private chat, board, song-page and document hosts |
| key | board keys (a capital letter, a dash and a number), UUIDs, 24-hex ids, tool-call and session ids |
| private-doc | the naming patterns of internal planning documents |

A clean run prints nothing and exits 0. Every hit prints as `path:line: [category] text`, with a credential's
text masked, and the exit is 1. A hit is fixed, never explained away.

The machine's own names are read at run time (`socket.gethostname()`, the user, `git config user.name` and
`user.email`), so the guard catches them without ever writing them into a public file. Anything else private
(an old project path, a person's name, an internal code word) goes in an extra file kept outside the repo:

```sh
python tools/public-guard/guard.py --extra ~/private/guard-extra.txt .
export PUBLIC_GUARD_EXTRA=~/private/guard-extra.txt      # or set it once
```

One regex a line, `#` for comments. The guard skips its own file, and its patterns are assembled from pieces
so that a copy of it would still pass.

## How to run it

```sh
python tools/public-guard/guard.py .                    # the whole tree
python tools/public-guard/guard.py --staged .           # the tree and what git is about to commit
```

Before every commit and before every push. Standard library only.

## What it does not do

- It cannot tell a person's words from anyone else's, or know that a paragraph was lifted from a private
  document. Reading every file before it goes out is still the rule; the guard is the second pair of eyes.
- It reads text files only. A picture's metadata or a binary is skipped.
- It is tuned to be noisy. Rewrite the text rather than loosening a pattern.
