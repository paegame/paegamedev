#!/usr/bin/env python3
r"""trello_agent.py: keep a Trello board as the picture of a markdown task table, with a guard that refuses credentials.

Needs:  Python 3.8+, standard library only; a Trello API key and token (in the environment or an env file).
Fits:   after every change to the team's task table: `sync` re-draws the board from it; the table stays the instruction.
Taken:  28 Oct 2026.

  python trello_agent.py [--config FILE] setup              # the board's lists and labels (idempotent)
  python trello_agent.py [--config FILE] sync [--dry-run]   # mirror the task table's rows onto cards
  python trello_agent.py card KEY "Title" --list "In progress" --labels Builder,Code [--desc "..."]
  python trello_agent.py move KEY Review                    # move a card by its key
  python trello_agent.py show                               # each list and its cards

The board, its lists, its labels, which agent wears which label and where the task table lives all come from a
JSON config (default: board.json beside this file; board.example.json is the template). A card is found by its key,
the text before " · " in its name, so a re-run updates a card in place instead of adding a twin.

The task table is any markdown table whose rows start with a key:

    | A7 | builder | Add the rain shader. Two passes, the second for puddles. | ready |

column 1 the key, 2 the agent, 3 the task, 4 its state. `sync` makes or updates one card a row: the title from the
task's first sentence, the label from the agent, the list from the state (done words -> Done, "taken" -> In progress,
"ready" -> Ready, anything else -> Waiting). With --dry-run and no credentials it prints the plan and sends nothing.

Credentials: TRELLO_KEY and TRELLO_TOKEN from the environment, else from the env file named by --env-file, by
$TRELLO_ENV_FILE, or trello.env beside the config. Keep that file out of git. With neither, every command that
would talk to Trello refuses and exits 2 before any request is made.

The guard: every card name, description, comment and checklist item goes through guard() before it is sent. It
refuses text that carries a credential's shape (key=..., Bearer ..., sk-..., ghp_..., Google and OAuth shapes,
Trello tokens) or any value found in the env file, plus any pattern listed under "refuse" in the config (money
words, private links, whatever your board must never show). A refusal sends nothing and exits non-zero.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = {}
AUTH = {}
SECRETS = set()

SECRET_SHAPES = re.compile(
    r"(?i)(?:\b|_)(api[_-]?key|access[_-]?token|refresh[_-]?token|token|key|secret|password|passwd)[\"']?\s*[:=]\s*"
    r"[\"']?[^\s\"']{8,}"
    r"|\bBearer\s+[A-Za-z0-9._-]{16,}|\bsk-[A-Za-z0-9_-]{16,}|\bghp_[A-Za-z0-9]{20,}|\bAIza[0-9A-Za-z_-]{30,}"
    r"|\bya29\.[0-9A-Za-z_-]{20,}|\b1//0[0-9A-Za-z_-]{20,}|\bGOCSPX-[0-9A-Za-z_-]{10,}|\bATTA[0-9A-Fa-f]{40,}")


# ------------------------------------------------------------------------------------------------ config, credentials

def load_config(path=None):
    path = path or os.environ.get("TRELLO_AGENT_CONFIG") or os.path.join(HERE, "board.json")
    if not os.path.isfile(path):
        raise SystemExit("no config at %s: copy board.example.json to board.json and edit it" % path)
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    base = os.path.dirname(os.path.abspath(path))
    cfg["_base"] = base
    cfg.setdefault("lists", ["Backlog", "Ready", "In progress", "Waiting", "Review", "Done"])
    cfg.setdefault("labels", {})
    cfg.setdefault("agent_labels", {})
    cfg.setdefault("default_label", next(iter(cfg["labels"]), ""))
    cfg.setdefault("done_words", ["done", "delivered", "merged", "published"])
    cfg.setdefault("refuse", [])
    cfg.setdefault("row_key", r"[A-Z]{1,4}-?\d+")
    for k in ("table", "ids_file"):
        if cfg.get(k) and not os.path.isabs(cfg[k]):
            cfg[k] = os.path.join(base, cfg[k])
    CFG.clear()
    CFG.update(cfg)
    return cfg


def env_file(arg=None):
    return arg or os.environ.get("TRELLO_ENV_FILE") or os.path.join(CFG.get("_base", HERE), "trello.env")


def read_env(path):
    vals = {}
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    vals[k.strip()] = v.strip().strip("\"'")
    except OSError:
        pass
    return vals


def load_auth(path=None, required=True):
    """Fill AUTH from the environment or the env file. Refuses (exit 2) when required and missing."""
    vals = read_env(env_file(path))
    SECRETS.update(v for v in vals.values() if len(v) >= 12)
    key = os.environ.get("TRELLO_KEY") or vals.get("TRELLO_KEY")
    token = os.environ.get("TRELLO_TOKEN") or vals.get("TRELLO_TOKEN")
    for v in (key, token):
        if v and len(v) >= 12:
            SECRETS.add(v)
    if key and token:
        AUTH.update({"key": key, "token": token})
        return True
    if required:
        print("refused: no Trello credentials (TRELLO_KEY and TRELLO_TOKEN in the environment or in %s); "
              "nothing was sent to Trello" % env_file(path), file=sys.stderr)
        raise SystemExit(2)
    return False


# ------------------------------------------------------------------------------------------------ the guard

def guard(*texts):
    """Refuse (SystemExit, nothing sent) when any text carries a credential or a refused pattern."""
    extra = [re.compile(p) for p in CFG.get("refuse", [])]
    for t in texts:
        if not t:
            continue
        if any(v in t for v in SECRETS) or SECRET_SHAPES.search(t):
            raise SystemExit("refused: the text looks like it carries a credential (a key, token, password or "
                             "secret); nothing was sent to Trello")
        for rx in extra:
            m = rx.search(t)
            if m:
                raise SystemExit("refused: the text matches a refused pattern (%r); nothing was sent to Trello"
                                 % m.group(0))


# ------------------------------------------------------------------------------------------------ the API

def api(method, path, **params):
    if not AUTH:
        load_auth()
    params.update(AUTH)
    url, data = "https://api.trello.com/1" + path, None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method), timeout=30) as r:
        return json.loads(r.read().decode())


def board():
    name = CFG["board"]
    for b in api("GET", "/members/me/boards", fields="name,url", filter="open"):
        if b["name"] == name:
            return b
    raise SystemExit("no open board named %s" % name)


def state(bid):
    lists = {l["name"]: l["id"] for l in api("GET", "/boards/%s/lists" % bid, fields="name")}
    labels = {l["name"]: l["id"] for l in api("GET", "/boards/%s/labels" % bid, fields="name,color") if l["name"]}
    cards = api("GET", "/boards/%s/cards" % bid, fields="name,idList,idLabels,desc")
    return lists, labels, cards


def setup():
    b = board()
    bid = b["id"]
    have = {l["name"]: l for l in api("GET", "/boards/%s/lists" % bid, fields="name,pos")}
    for name in CFG["lists"]:
        if name not in have:
            have[name] = api("POST", "/lists", name=name, idBoard=bid, pos="bottom")
    for i, name in enumerate(CFG["lists"]):  # keep the config's order whatever was there
        api("PUT", "/lists/%s" % have[name]["id"], pos=str((i + 1) * 1024))
    labels = api("GET", "/boards/%s/labels" % bid, fields="name,color")
    named = {l["name"] for l in labels if l["name"]}
    for name, color in CFG["labels"].items():
        if name in named:
            continue
        blank = next((l for l in labels if not l["name"] and l["color"] == color), None)
        if blank:  # name the board's default label of that colour
            api("PUT", "/labels/%s" % blank["id"], name=name)
            blank["name"] = name
        else:
            api("POST", "/labels", name=name, color=color, idBoard=bid)
    lists, labels, _ = state(bid)
    if CFG.get("ids_file"):
        with open(CFG["ids_file"], "w", encoding="utf-8") as f:
            json.dump({"board": bid, "url": b["url"], "lists": lists, "labels": labels}, f, indent=1)
    print("set up:", b["name"])


def upsert(lists, labels, cards, key, title, list_name, label_names, desc=None):
    name = "%s · %s" % (key, title)
    guard(name, desc)
    ids = ",".join(labels[n] for n in label_names if n in labels)
    hit = next((c for c in cards if c["name"].split(" · ", 1)[0] == key), None)
    params = {"name": name, "idList": lists[list_name], "idLabels": ids}
    if desc is not None:
        params["desc"] = desc[:16000]
    if hit:
        api("PUT", "/cards/%s" % hit["id"], **params)
        return "updated"
    api("POST", "/cards", pos="top" if list_name != "Done" else "bottom", **params)
    return "added"


# ------------------------------------------------------------------------------------------------ the table

def column_for(state_text):
    s = state_text.lower()
    if re.search(r"\b(?:%s)\b" % "|".join(re.escape(w) for w in CFG["done_words"]), s):
        return "Done"
    if s.startswith("taken") or "taken (" in s[:40]:
        return "In progress"
    if s.startswith("ready"):
        return "Ready"
    return "Waiting"  # waiting, held, blocked


def rows():
    table = CFG.get("table")
    if not table or not os.path.isfile(table):
        raise SystemExit("no task table at %s (set \"table\" in the config)" % table)
    key_rx = re.compile(r"^\|\s*(%s)\s*\|" % CFG["row_key"])
    with open(table, encoding="utf-8") as f:
        for line in f:
            if not key_rx.match(line):
                continue
            cells = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(cells) < 4:
                continue
            key, agent_txt, task, st = cells[0], cells[1], cells[2], cells[3]
            agent = next((v for k, v in CFG["agent_labels"].items() if k in agent_txt.lower()), CFG["default_label"])
            title = re.sub(r"\*\*", "", task).split(". ")[0].strip().rstrip(".")
            title = (title[:110] + "…") if len(title) > 111 else title
            desc = ("**Agent:** %s\n\n**State:** %s\n\n**The row:** %s\n\n"
                    "_Mirrored from the task table, row %s; the row is the instruction, this card its picture._"
                    % (agent_txt, st, task, key))
            yield key, title, agent, st, desc


def sync(dry):
    if dry and not AUTH:
        for key, title, agent, st, desc in rows():
            guard("%s · %s" % (key, title), desc)
            print(key, "would go to", column_for(st), "as", agent, "-", title)
        print("(dry run, no credentials: nothing was sent)")
        return
    lists, labels, cards = state(board()["id"])
    for key, title, agent, st, desc in rows():
        col = column_for(st)
        if dry:
            guard("%s · %s" % (key, title), desc)
            hit = any(c["name"].split(" · ", 1)[0] == key for c in cards)
            print(key, "would be", "updated" if hit else "added", "->", col)
        else:
            print(key, upsert(lists, labels, cards, key, title, col, [agent], desc), "->", col)


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Keep a Trello board as the picture of a markdown task table.")
    ap.add_argument("--config", help="the board config (default: board.json beside this file, or $TRELLO_AGENT_CONFIG)")
    ap.add_argument("--env-file", help="the credentials file (default: $TRELLO_ENV_FILE, else trello.env beside the config)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup")
    sub.add_parser("show")
    s = sub.add_parser("sync")
    s.add_argument("--dry-run", action="store_true")
    c = sub.add_parser("card")
    c.add_argument("key")
    c.add_argument("title")
    c.add_argument("--list", default="Backlog")
    c.add_argument("--labels", default="")
    c.add_argument("--desc")
    m = sub.add_parser("move")
    m.add_argument("key")
    m.add_argument("list")
    a = ap.parse_args(argv)

    load_config(a.config)
    dry = a.cmd == "sync" and a.dry_run
    load_auth(a.env_file, required=not dry)

    if a.cmd == "setup":
        setup()
    elif a.cmd == "sync":
        sync(dry)
    elif a.cmd == "card":
        guard(a.title, a.desc)
        lists, labels, cards = state(board()["id"])
        names = [n.strip() for n in a.labels.split(",") if n.strip()]
        print(a.key, upsert(lists, labels, cards, a.key, a.title, a.list, names, a.desc), "->", a.list)
    elif a.cmd == "move":
        lists, _, cards = state(board()["id"])
        hit = next((c for c in cards if c["name"].split(" · ", 1)[0] == a.key), None)
        if not hit:
            raise SystemExit("no card with the key %s" % a.key)
        api("PUT", "/cards/%s" % hit["id"], idList=lists[a.list])
        print(a.key, "->", a.list)
    elif a.cmd == "show":
        lists, labels, cards = state(board()["id"])
        by_id = {v: k for k, v in labels.items()}
        order = CFG["lists"]
        for name, lid in sorted(lists.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else 99):
            print("== %s" % name)
            for card in (x for x in cards if x["idList"] == lid):
                print("  ", card["name"][:100], [by_id.get(i, "?") for i in card["idLabels"]])


if __name__ == "__main__":
    main()
