#!/usr/bin/env python3
"""runner_example.py: a catch-up run for a Trello board, dry by default: every move, comment and card listed, nothing sent.

Needs:  Python 3.8+, standard library only; trello_agent.py beside it, its config, and Trello credentials.
Fits:   after a working session, when several cards have to move at once: write the run, read the dry output, then --go.
Taken:  28 Oct 2026. Every card name and comment below is made up; replace them with yours.

    python runner_example.py [--config FILE]          # the dry run: prints what it would do, sends nothing
    python runner_example.py [--config FILE] --go     # the same run, sent

The shape, in order:

  1. Read the board once (lists, labels, cards) and count the cards per list.
  2. Every text goes through ok() first: a local check for words and links this board must never show, then
     trello_agent.guard() for credentials. A refused text is listed and skipped; the rest of the run goes on.
  3. The run itself: plain calls (move, comment, checklist, add), one block per card, readable as a list.
  4. Count again and print before/after, so a run that moved the wrong number of cards shows it.

Cards are found by their exact name here; a board whose cards carry keys ("A7 · Title") can find them by key
the way trello_agent.py does.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trello_agent as T  # noqa: E402

ap = argparse.ArgumentParser(description="A dry-run-first catch-up run for a Trello board.")
ap.add_argument("--config", help="the board config (as for trello_agent.py)")
ap.add_argument("--go", action="store_true", help="send the run (default: dry)")
args = ap.parse_args()
DRY = not args.go

T.load_config(args.config)
T.load_auth()  # refuses (exit 2) before any request when there are no credentials

b = T.board()
LISTS, LABELS, CARDS = T.state(b["id"])
BY_NAME = {c["name"]: c for c in CARDS}
LIST_NAME = {v: k for k, v in LISTS.items()}

# words and links this board must never carry, on top of the credential guard (bracketed letters keep this
# repo's own public guard from matching its own example)
BAD = re.compile(r"(?i)https?://|www\.|\bf[u]nd(?:ing|s)?\b|\bspons[o]r|\bpric[e]")
refused = []


def counts():
    out = {}
    for c in CARDS:
        name = LIST_NAME.get(c["idList"], "?")
        out[name] = out.get(name, 0) + 1
    return out


def ok(*texts):
    for s in texts:
        if s and BAD.search(s):
            refused.append("own check: %r in %s" % (BAD.search(s).group(0), s[:60]))
            return False
    try:
        T.guard(*texts)
    except SystemExit as e:
        refused.append(str(e))
        return False
    return True


def card(name):
    if name not in BY_NAME:
        raise SystemExit("no card named %r on the board: fix the run before sending it" % name)
    return BY_NAME[name]


def move(name, lst, pos="bottom"):
    c = card(name)
    if not DRY:
        T.api("PUT", "/cards/%s" % c["id"], idList=LISTS[lst], pos=pos)
    print("moved", name[:60], "->", lst)


def comment(name, text):
    c = card(name)
    if not ok(text):
        print("REFUSED comment on", name[:60])
        return
    if not DRY:
        T.api("POST", "/cards/%s/actions/comments" % c["id"], text=text)
    print("commented", name[:60])


def checklist(name, title, items):
    c = card(name)
    if not ok(title, *items):
        print("REFUSED checklist", title)
        return
    if not DRY:
        cl = T.api("POST", "/checklists", idCard=c["id"], name=title)
        for it in items:
            T.api("POST", "/checklists/%s/checkItems" % cl["id"], name=it)
    print("checklist", title, "(%d items)" % len(items))


def add(name, lst, labels, desc):
    if not ok(name, desc):
        print("REFUSED add", name)
        return None
    if name in BY_NAME:
        raise SystemExit("a card named %r already exists" % name)
    if not DRY:
        T.api("POST", "/cards", name=name, idList=LISTS[lst], desc=desc,
              idLabels=",".join(LABELS[n] for n in labels if n in LABELS),
              pos="bottom" if lst == "Done" else "top")
    print("added", name, "->", lst)
    return name


before = counts()

# ------------------------------------------------------------------ the run (made-up cards; write your own)

move("Rain shader", "Done")
comment("Rain shader", "Merged. Two passes; the puddle pass costs 0.3 ms at 1440p in the market street.")

move("Market street night walk", "In progress")
checklist("Market street night walk", "What the walk checks", [
    "The three marked corners captured at 22:00",
    "The lamp colour read beside the reference",
    "Two boots from a cold start, no hang",
])

add("Door opens through the wall", "Backlog", ["Code"],
    "Seen on the walk: the shop door's swing clips the wall by about 10 cm. Repro: open it from inside.")

# ------------------------------------------------------------------ the counts

if not DRY:
    LISTS, LABELS, CARDS = T.state(b["id"])
    LIST_NAME = {v: k for k, v in LISTS.items()}
print("before", before, sum(before.values()))
print("after ", counts() if not DRY else "(dry run: unchanged)")
print("refused", refused)
print("DRY RUN: nothing was sent; run again with --go" if DRY else "sent")
