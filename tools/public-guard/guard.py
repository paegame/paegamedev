#!/usr/bin/env python3
"""guard.py: scan a tree, and optionally the staged diff, for things a public repo must never carry.

Needs:  Python 3.8+, standard library only; git on PATH for --staged, --expect and --history.
Fits:   the last step before any commit or push of a public drop: a clean run prints nothing and exits 0.
Taken:  28 Oct 2026; drive, MSYS and UNC paths, other copies of this repo, bare agent ids, --expect and
        --history added 6 Dec 2026.

    python guard.py [PATH ...]              scan files and folders (default: the current folder)
    python guard.py --staged [--repo DIR]   also scan the lines added in `git diff --cached`, and refuse a
                                            staged path that git would ignore
    python guard.py --staged --expect F ... also refuse unless the staged set is exactly these files
    python guard.py --history [--repo DIR]  also scan every line ever added and every commit message
    python guard.py --extra FILE            add your own patterns, one regex a line ('#' starts a comment)

What it looks for, by category:

  credential   key and token shapes (api_key=..., Bearer ..., sk-..., ghp_..., AKIA..., Google and OAuth
               shapes, private key blocks) and long base64-like runs that mix letters and digits
  business     money and company words a tooling repo has no reason to carry
  rig          absolute paths of any kind (a drive letter, a home folder, an MSYS or WSL drive path, a UNC
               share), this machine's host name and user name, the git identity's name and email, GPU
               driver versions, and a reference to this repo under any account but the one its origin
               remote names
  email        any email address outside the example.com family
  link         chat, board and private-document hosts
  key          board keys and agent or session ids (a capital letter, a dash and a number; 24-hex ids, UUIDs,
               tool-call ids, agent ids with or without their prefix)
  private-doc  the naming patterns of internal planning documents

Every hit prints as `path:line: [category] text` (a credential's text is masked) and the exit code is 1.
Clean: no output, exit 0. Patterns that name THIS machine (host, user, git identity, the origin's account)
are read at run time, never written into this file; anything else private (an old account name, a
person's name) goes in an --extra file kept outside the repo (or in the PUBLIC_GUARD_EXTRA environment
variable, a path). The guard skips its own file: its patterns are assembled from pieces so that they
would not match themselves anyway.
"""
import argparse
import getpass
import os
import re
import socket
import subprocess
import sys

SELF = os.path.realpath(os.path.abspath(__file__))
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}


def j(*parts):
    """Join pattern pieces, so no whole pattern sits in this file as a literal."""
    return "".join(parts)


def words(*ws):
    return r"\b(?:" + "|".join(ws) + r")\b"


PATTERNS = [
    # credentials
    ("credential", re.compile(j(r"(?i)(?:\b|_)(?:api[_-]?", "key|access[_-]?", "token|refresh[_-]?", "token|",
                                "tok", "en|ke", "y|sec", "ret|pass", "word|pass", "wd)", r"[\"']?\s*[:=]\s*[\"']?",
                                r"(?=[^\s\"'<>{}()]*\d)[^\s\"'<>{}()]{8,}"))),
    ("credential", re.compile(j(r"\bBear", r"er\s+[A-Za-z0-9._-]{16,}"))),
    ("credential", re.compile(j(r"\bs", r"k-[A-Za-z0-9_-]{16,}"))),
    ("credential", re.compile(j(r"\bgh", r"[pousr]_[A-Za-z0-9]{20,}"))),
    ("credential", re.compile(j(r"\bAK", r"IA[0-9A-Z]{16}\b"))),
    ("credential", re.compile(j(r"\bAI", r"za[0-9A-Za-z_-]{30,}"))),
    ("credential", re.compile(j(r"\bya", r"29\.[0-9A-Za-z_-]{20,}"))),
    ("credential", re.compile(j(r"\b1//", r"0[0-9A-Za-z_-]{20,}"))),
    ("credential", re.compile(j(r"\bGOC", r"SPX-[0-9A-Za-z_-]{10,}"))),
    ("credential", re.compile(j(r"\bAT", r"TA[0-9A-Fa-f]{40,}"))),
    ("credential", re.compile(j(r"-----BEGIN [A-Z ]*PRIV", r"ATE KEY-----"))),
    # business
    ("business", re.compile(j("(?i)", words(j("fu", "nd", r"(?:ing|ed|s|raise|raising)?"), j("gra", "nts?"),
                                             j("spon", r"sor(?:s|ship|ships|ed)?"), j("back", "ers?"),
                                             j("inves", "tors?"), j("LL", "C"), j("sal", "es"), j("pric", r"(?:es|ed|ing)"),
                                             j("subscri", r"ptions?"), j("cred", "its?"), j("reve", "nue"),
                                             j("invo", "ices?"), j("roya", r"lt(?:y|ies)"), j("pay", "outs?"),
                                             j("mone", "tiz", r"\w*"), j("meg", "agr", "ants?"), j("kick", "starter"),
                                             j("patr", "eon"), j("entit", r"(?:y|ies)"), j("paid ", r"(?:plan|tier)s?"),
                                             j("pro ", "plan"), j("prem", "ier plan"))))),
    # the singular noun on its own, except right after "no" (an image prompt's list of things the picture must
    # not show, "no sticker, no barcode", is not a business matter)
    ("business", re.compile(j(r"(?i)(?<!\bno )\bpri", r"ce\b"))),
    ("business", re.compile(j(r"\$\s?", r"\d"))),
    # rig: home folders and driver versions (this machine's names are added at run time); macOS's
    # /Users/Shared is the engine's default install place, not anybody's home
    ("rig", re.compile(j(r"(?i)\b[A-Z]:[\\/]+", r"Users[\\/]+[^\\/\s\"']+"))),
    ("rig", re.compile(j(r"(?<![\w.])/(?:Us", r"ers|ho", r"me)/(?!<|\{|\$|you\b|me\b|user\b|Shared\b)",
                         r"[A-Za-z][\w.-]*"))),
    # any drive path at all (a default belongs in an environment variable, never a drive letter), the same
    # drive as MSYS or WSL writes it (/c/..., /mnt/c/...), and a UNC share (\\host\share)
    ("rig", re.compile(j(r"(?<![\w])[A-Za-z]", r":[\\/]"))),
    ("rig", re.compile(j(r"(?<![\w.:/~-])/(?:mn", r"t/)?[A-Za-z]/(?=[\w.~-])"))),
    ("rig", re.compile(j(r"(?<![\\\w])\\\\", r"[A-Za-z0-9._$-]+\\[A-Za-z0-9._$-]+"))),
    ("rig", re.compile(j(r"(?i)\bdriv", r"er\s+(?:version\s+)?\d{3}\.\d{2}\b"))),
    ("rig", re.compile(j(r"(?i)\bTdr", r"Delay\b"))),
    # email (the example.com family is fine, and so is a service's no-reply address, which is nobody's
    # mailbox: a co-author trailer carries one)
    ("email", re.compile(j(r"(?<![\w.%+-])(?!no-?reply@)[A-Za-z0-9._%+-]+@(?!(?:[\w-]+\.)*example\.(?:com|org|net)\b)",
                           r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"))),
    # links to private places
    ("link", re.compile(j(r"(?i)\bcla", r"ude\.ai\b"))),
    ("link", re.compile(j(r"(?i)(?<!api\.)\btre", r"llo\.com\b"))),  # a board link; the API host is not one
    ("link", re.compile(j(r"(?i)\bsu", r"no\.com/song\b"))),
    ("link", re.compile(j(r"(?i)\bchat", r"gpt\.com/(?:c|share)/"))),
    ("link", re.compile(j(r"(?i)\b(?:docs|drive)\.goo", r"gle\.com\b"))),
    # board keys and ids
    ("key", re.compile(j(r"\b[TPC]", r"-\d{1,4}\b"))),
    ("key", re.compile(j(r"\bT", r"\d{1,3}\b"))),
    ("key", re.compile(j(r"(?i)\b[0-9a-f]{8}", r"-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"))),
    ("key", re.compile(j(r"\b[0-9a-f]{2", r"4,}\b"))),
    ("key", re.compile(j(r"\b(?:too", r"lu|ms", r"g|sess", r"ion|ses", r"n|re", r"q|age", r"nt)[_-](?=[A-Za-z0-9]*\d)",
                         r"[A-Za-z0-9]{8,}\b"))),
    # an agent id without its prefix: the letter a and sixteen hex digits
    ("key", re.compile(j(r"\ba[0-9a-f]{1", r"6}\b"))),
    # private documents
    ("private-doc", re.compile(j(r"\bDecis", r"ions?-\d"))),
    ("private-doc", re.compile(j(r"(?i)\bdecis", r"ion \d{2,}\b"))),
    ("private-doc", re.compile(j(r"-Bri", r"ef\.md\b"))),
    ("private-doc", re.compile(j(r"-Lan", r"ded\.md\b"))),
    ("private-doc", re.compile(j(r"\bLand", r"ing[- ]\d"))),
    ("private-doc", re.compile(j(r"(?i)\bFixes-Sw", r"eep\b"))),
    ("private-doc", re.compile(j(r"(?i)\bTop-Tw", r"enty\b"))),
    ("private-doc", re.compile(j(r"(?i)\bTEAM-TA", r"SKS\b"))),
    ("private-doc", re.compile(j(r"(?i)\bDocs[\\/]Pl", r"ans\b"))),
    ("private-doc", re.compile(j(r"\bMEM", r"ORY\.md\b"))),
    ("private-doc", re.compile(j(r"(?i)\bthe own", r"er\b"))),
]

# files that hold credentials by their nature, whatever is in them
CRED_FILE = re.compile(j(r"(?i)(?:^|[\\/])(?:\.e", r"nv(?:\.[\w-]+)?|[\w-]+\.e", r"nv|client_sec", r"ret[\w.-]*\.json|",
                         r"[\w-]*tok", r"en[\w-]*\.json|[\w-]+\.(?:pem|p12|pfx|key))$"))

B64 = re.compile(r"[A-Za-z0-9+/_=-]{40,}")


def b64_like(s):
    """A long run that mixes upper, lower and digits reads as an encoded secret."""
    return (re.search(r"[A-Z]", s) and re.search(r"[a-z]", s) and re.search(r"\d", s)
            and not re.fullmatch(r"[A-Za-z_-]+", s))


def runtime_patterns():
    """This machine's own names: never written into the file, always checked."""
    out, names = [], set()
    try:
        names.add(socket.gethostname())
    except OSError:
        pass
    try:
        names.add(getpass.getuser())
    except Exception:
        pass
    for k in ("user.name", "user.email"):
        try:
            v = subprocess.run(["git", "config", k], capture_output=True, text=True).stdout.strip()
            if v:
                names.add(v)
                if k == "user.email":
                    names.add(v.split("@", 1)[0])
        except OSError:
            pass
    for n in names:
        n = (n or "").strip()
        if len(n) >= 3 and n.lower() not in {"user", "root", "admin", "runner", "localhost"}:
            out.append(("rig", re.compile(r"(?i)(?<![\w])" + re.escape(n) + r"(?![\w])")))
    owner, repo = origin_names()
    if owner and repo:
        # this repo's name under any other account: an old home of the repo, or somebody's private fork
        out.append(("rig", re.compile(r"(?i)(?<![\w.-])(?!" + re.escape(owner) + r"/)[\w.-]+/" + re.escape(repo) +
                                      r"(?![\w-])")))
    return out


def origin_names(repo="."):
    """(account, repo name) from the origin remote's URL, or (None, None) without one."""
    try:
        url = subprocess.run(["git", "-C", repo, "remote", "get-url", "origin"], capture_output=True,
                             text=True).stdout.strip()
    except OSError:
        return None, None
    m = re.search(r"[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", url)
    return (m.group(1), m.group(2)) if m else (None, None)


def extra_patterns(path):
    out = []
    if not path:
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.strip() and not line.lstrip().startswith("#"):
                out.append(("extra", re.compile(line)))
    return out


def mask(cat, text):
    if cat in ("credential",):
        return text[:4] + "..." + " (%d chars)" % len(text)
    return text if len(text) <= 80 else text[:77] + "..."


def scan_line(pats, line):
    hits = []
    for cat, rx in pats:
        for m in rx.finditer(line):
            hits.append((cat, m.group(0)))
    for m in B64.finditer(line):
        if b64_like(m.group(0)):
            hits.append(("credential", m.group(0)))
    return hits


def is_text(path):
    try:
        with open(path, "rb") as f:
            return b"\0" not in f.read(8192)
    except OSError:
        return False


def files_under(paths):
    """(path, name as the repo sees it): the name is relative to the folder given, so the folder's own
    absolute location is never judged, only what lies inside it."""
    for p in paths:
        if os.path.isfile(p):
            yield p, os.path.basename(p)
            continue
        for dp, dns, fns in os.walk(p):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for fn in sorted(fns):
                f = os.path.join(dp, fn)
                yield f, os.path.relpath(f, p)


def scan_tree(pats, paths, report):
    for f, name in files_under(paths):
        if os.path.realpath(os.path.abspath(f)) == SELF:
            continue
        if CRED_FILE.search(name):
            report("%s:0: [credential] a credential file by its name" % f)
        name_hits = scan_line(pats, name.replace("\\", "/"))
        for cat, text in name_hits:
            report("%s:0: [%s] (in the file name) %s" % (f, cat, mask(cat, text)))
        if not is_text(f):
            continue
        with open(f, encoding="utf-8", errors="replace") as fh:
            for n, line in enumerate(fh, 1):
                for cat, text in scan_line(pats, line):
                    report("%s:%d: [%s] %s" % (f, n, cat, mask(cat, text)))


def git_out(repo, *args, stdin=None):
    return subprocess.run(["git", "-C", repo] + list(args), input=stdin, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout


def scan_diff(pats, top, diff, label, report):
    """The added lines of a unified diff (-U0), skipping this file's own."""
    cur, ln = None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
            if cur and os.path.realpath(os.path.join(top, cur)) == SELF:
                cur = None
            continue
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            ln = int(m.group(1)) if m else 0
            continue
        if cur and line.startswith("+"):
            for cat, text in scan_line(pats, line[1:]):
                report("%s %s:%d: [%s] %s" % (label, cur, ln, cat, mask(cat, text)))
            ln += 1


def scan_staged(pats, repo, report, expect=None):
    try:
        top = git_out(repo, "rev-parse", "--show-toplevel").strip()
        diff = git_out(repo, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff")
        names = [n for n in git_out(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if n]
        every = [n for n in git_out(repo, "diff", "--cached", "--name-only").splitlines() if n]
    except (OSError, subprocess.CalledProcessError) as e:
        report("--staged: git failed in %s: %s" % (repo, e))
        return
    scan_diff(pats, top, diff, "staged", report)
    # a staged path git would ignore (--no-index, so a force-added path is still seen; a "!" rule is no hit)
    if names:
        r = subprocess.run(["git", "-C", top, "check-ignore", "--no-index", "-v", "--stdin"], input="\n".join(names),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        for line in r.stdout.splitlines():
            src, _, path = line.partition("\t")
            if path and ":!" not in src:
                report("staged %s:0: [ignored] git would ignore this path (%s)" % (path, src))
    if expect is not None:
        want = {os.path.relpath(os.path.abspath(p), top).replace("\\", "/") for p in expect}
        have = set(every)
        extra, missing = sorted(have - want), sorted(want - have)
        if extra or missing:
            report("staged: the staged set is not the named set (extra: %s; named with no change staged: %s)"
                   % (", ".join(extra) or "none", ", ".join(missing) or "none"))


def scan_history(pats, repo, report):
    """Every commit message and every line ever added, on every branch."""
    try:
        top = git_out(repo, "rev-parse", "--show-toplevel").strip()
        log = git_out(repo, "log", "--all", "-p", "-U0", "--no-color", "--no-ext-diff", "--format=%x00%h%n%B%x01")
    except (OSError, subprocess.CalledProcessError) as e:
        report("--history: git failed in %s: %s" % (repo, e))
        return
    for chunk in log.split("\0")[1:]:
        head, _, diff = chunk.partition("\x01")
        sha, _, msg = head.partition("\n")
        for n, line in enumerate(msg.splitlines(), 1):
            for cat, text in scan_line(pats, line):
                report("history %s message:%d: [%s] %s" % (sha, n, cat, mask(cat, text)))
        scan_diff(pats, top, diff, "history " + sha, report)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Scan a tree (and the staged diff) for what a public repo must not carry.")
    ap.add_argument("paths", nargs="*", default=["."], help="files or folders to scan (default: .)")
    ap.add_argument("--staged", action="store_true",
                    help="also scan the lines added in git diff --cached, and refuse a staged path git would ignore")
    ap.add_argument("--expect", nargs="+", metavar="FILE",
                    help="with --staged: refuse unless the staged set is exactly these files")
    ap.add_argument("--history", action="store_true",
                    help="also scan every commit message and every line ever added, on every branch")
    ap.add_argument("--repo", default=".", help="the repo for --staged and --history (default: .)")
    ap.add_argument("--extra", default=os.environ.get("PUBLIC_GUARD_EXTRA"),
                    help="a file of extra regexes, one a line (default: $PUBLIC_GUARD_EXTRA)")
    a = ap.parse_args(argv)
    if a.expect and not a.staged:
        ap.error("--expect needs --staged")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    pats = PATTERNS + runtime_patterns() + extra_patterns(a.extra)
    hits = []
    scan_tree(pats, a.paths, hits.append)
    if a.staged:
        scan_staged(pats, a.repo, hits.append, a.expect)
    if a.history:
        scan_history(pats, a.repo, hits.append)
    for h in hits:
        print(h)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
