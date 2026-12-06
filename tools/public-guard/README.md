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
| rig | absolute paths of any kind (a drive letter, a home folder, a drive as MSYS and WSL write it with the letter between slashes, a UNC share path), GPU driver versions, this machine's own host name, user name and git identity, and this repo's name under any account but the origin remote's |
| email | any address outside the `example.com` family, except a service's `noreply@` address (a co-author trailer carries one; it is nobody's mailbox) |
| link | private chat, board, song-page and document hosts |
| key | board keys (a capital letter, a dash and a number), UUIDs, 24-hex ids, tool-call, request and session ids, agent ids with or without their `agent-` prefix |
| private-doc | the naming patterns of internal planning documents |
| ignored | (with `--staged`) a staged path that git would ignore, even one added with `--force` |

A clean run prints nothing and exits 0. Every hit prints as `path:line: [category] text`, with a credential's
text masked, and the exit is 1. A hit is fixed, never explained away.

The machine's own names are read at run time (`socket.gethostname()`, the user, `git config user.name` and
`user.email`, the account in `git remote get-url origin`), so the guard catches them without ever writing them
into a public file. If the repo moved from another account, the old account's name is caught by the "this repo
under any other account" shape wherever it is written as `account/repo`; written on its own, it is caught only if
you put it in an extra file. Anything else private (an old account name, an old project path, a person's name, an
internal code word) goes in an extra file kept outside the repo:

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
python tools/public-guard/guard.py . --staged --expect README.md docs/new.md   # and nothing else is staged
python tools/public-guard/guard.py --history .          # every commit message and every line ever added
```

Before every commit and before every push. Standard library only.

`--expect` is for committing by named files: stage the files you mean, then name them again to the guard, and it
refuses if anything else is staged or a named file has no change staged. It takes every word after it as a file,
so put the folder to scan first. A stray file swept into a commit is
how a credential once reached a private repo's history; naming files twice costs nothing.

`--history` reads `git log --all -p`: every line ever added on every branch, and every commit message. Run it once
before a repo goes public. A hit there is in the history for good unless the history is rewritten, which is a
decision for whoever owns the repo, not for the guard; the guard only reports it.

## What it does not do

- It cannot tell a person's words from anyone else's, or know that a paragraph was lifted from a private
  document. Reading every file before it goes out is still the rule; the guard is the second pair of eyes.
- It reads text files only. A picture's metadata or a binary is skipped.
- It is tuned to be noisy. Rewrite the text rather than loosening a pattern.
