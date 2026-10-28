#!/usr/bin/env python3
r"""editor_lock.py: one Unreal editor, many agents, one holder at a time, first come first served.

Needs:  Python 3.8+, standard library only; any OS. git on PATH only for the default root.
Fits:   around every editor session an agent runs (Play, imports, captures, relaunches): acquire first, release last.
Taken:  28 Oct 2026.

  editor_lock.py acquire <holder> [minutes]   take the editor. Waits up to [minutes] (default 9, so a shell call
                                              with a ten-minute ceiling never times out inside it) and exits 2 if
                                              it is still busy: call it again until it exits 0. Your place in the
                                              queue is kept between calls.
  editor_lock.py release <holder>             give it back. Only the holder's own name releases it.
  editor_lock.py status                       who holds it, for how long, who is waiting, the last log lines
  editor_lock.py break <reason>               for the coordinator only: clear a lock whose holder died

The lock is a directory (mkdir is atomic on every file system an editor runs on) under the root's Saved/
folder, so every git worktree that points its root at the same main checkout sees the same lock:

  Saved/editor.lock/{holder,epoch}   who holds it and since when
  Saved/editor.queue/<epoch>__<name> one ticket per waiter, oldest first
  Saved/editor.lock.log              every acquire, release, expiry and break, time-stamped

A waiter that has not called for twenty minutes has stopped waiting and loses its place. Holding the lock
is a promise: nobody else starts or stops Play, relaunches, imports or captures, and the holder stops Play
and leaves the level clean before releasing.

Root:  --root DIR, else $PAE_PROJECT, else the main checkout of the git repo you are in (so all worktrees
       share one lock), else the current folder.
"""
import os
import shutil
import subprocess
import sys
import time

EXPIRE = 1200  # a waiter silent this long has stopped waiting
USAGE = ("usage: editor_lock.py [--root DIR] acquire <holder> [minutes] | release <holder> | status | "
         "break <reason>")


def default_root():
    env = os.environ.get("PAE_PROJECT")
    if env:
        return env
    try:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, check=True).stdout.strip()
        if common:
            return os.path.dirname(os.path.abspath(common))  # the main checkout owns .git
    except (OSError, subprocess.CalledProcessError):
        pass
    return os.getcwd()


class Lock:
    def __init__(self, root):
        saved = os.path.join(os.path.abspath(root), "Saved")
        self.lock = os.path.join(saved, "editor.lock")
        self.queue = os.path.join(saved, "editor.queue")
        self.logf = os.path.join(saved, "editor.lock.log")

    # ---------------------------------------------------------------- small helpers
    @staticmethod
    def now():
        return time.strftime("%Y-%m-%d %H:%M:%S")

    def log(self, line):
        with open(self.logf, "a", encoding="utf-8", newline="\n") as f:
            f.write("%s %s\n" % (self.now(), line))

    @staticmethod
    def read(path):
        try:
            with open(path, encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            return ""

    @staticmethod
    def write(path, text):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")

    @staticmethod
    def touch(path):
        with open(path, "a"):
            pass
        os.utime(path, None)

    def holder(self):
        return self.read(os.path.join(self.lock, "holder"))

    def held_min(self):
        try:
            t = int(self.read(os.path.join(self.lock, "epoch")))
        except ValueError:
            t = int(time.time())
        return (int(time.time()) - t) // 60

    def tickets(self):
        try:
            return sorted(os.listdir(self.queue))
        except OSError:
            return []

    def ticket_of(self, who):
        for t in self.tickets():
            if t.endswith("__" + who):
                return t
        return None

    def first_live_ticket(self):
        for t in self.tickets():
            p = os.path.join(self.queue, t)
            try:
                age = time.time() - os.path.getmtime(p)
            except OSError:
                continue
            if age > EXPIRE:
                self.log("EXPIRED %s (stopped waiting)" % t.split("__", 1)[-1])
                try:
                    os.remove(p)
                except OSError:
                    pass
                continue
            return t
        return None

    def waiting(self):
        return "".join(t.split("__", 1)[-1] + " " for t in self.tickets())

    # ---------------------------------------------------------------- the verbs
    def acquire(self, who, minutes):
        if self.holder() == who and os.path.isdir(self.lock):
            print("EDITOR_LOCK already held by %s" % who)
            return 0
        t = self.ticket_of(who)
        if not t:
            t = "%d__%s" % (int(time.time()), who)
            self.touch(os.path.join(self.queue, t))
            self.log("WAITING %s" % who)
        deadline = time.time() + minutes * 60
        while True:
            self.touch(os.path.join(self.queue, t))  # still waiting: keep the ticket fresh
            if self.first_live_ticket() == t:
                try:
                    os.mkdir(self.lock)
                    got = True
                except FileExistsError:
                    got = False
                if got:
                    self.write(os.path.join(self.lock, "holder"), who)
                    self.write(os.path.join(self.lock, "epoch"), str(int(time.time())))
                    try:
                        os.remove(os.path.join(self.queue, t))
                    except OSError:
                        pass
                    self.log("ACQUIRE %s" % who)
                    print("EDITOR_LOCK acquired by %s" % who)
                    return 0
            if time.time() >= deadline:
                print("EDITOR_LOCK busy: held by '%s' for %d min; queue: %s; call acquire again"
                      % (self.holder(), self.held_min(), self.waiting()))
                return 2
            time.sleep(min(15, max(0.0, deadline - time.time())) or 0.1)

    def release(self, who):
        t = self.ticket_of(who)
        if t:
            try:
                os.remove(os.path.join(self.queue, t))
            except OSError:
                pass
        if not os.path.isdir(self.lock):
            print("EDITOR_LOCK was not held")
            return 0
        if self.holder() != who:
            print("EDITOR_LOCK is held by '%s', not '%s': not released" % (self.holder(), who))
            return 1
        self.log("RELEASE %s after %d min" % (who, self.held_min()))
        shutil.rmtree(self.lock, ignore_errors=True)
        print("EDITOR_LOCK released by %s" % who)
        return 0

    def status(self):
        if os.path.isdir(self.lock):
            print("held by '%s' for %d min" % (self.holder(), self.held_min()))
        else:
            print("free")
        print("waiting: %s" % self.waiting())
        try:
            with open(self.logf, encoding="utf-8", errors="replace") as f:
                for line in f.read().splitlines()[-8:]:
                    print(line)
        except OSError:
            pass
        return 0

    def brk(self, reason):
        self.log("BREAK (was '%s', %d min): %s" % (self.holder(), self.held_min(), reason))
        shutil.rmtree(self.lock, ignore_errors=True)
        print("EDITOR_LOCK broken")
        return 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = list(argv[1:])
    root = None
    if len(args) >= 2 and args[0] == "--root":
        root, args = args[1], args[2:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        print(USAGE)
        return 0 if args else 64
    lk = Lock(root or default_root())
    os.makedirs(lk.queue, exist_ok=True)
    verb = args[0]
    if verb == "acquire":
        if len(args) < 2 or not args[1]:
            print("usage: editor_lock.py acquire <holder> [minutes]")
            return 64
        minutes = float(args[2]) if len(args) > 2 and args[2] else 9
        return lk.acquire(args[1], minutes)
    if verb == "release":
        if len(args) < 2 or not args[1]:
            print("usage: editor_lock.py release <holder>")
            return 64
        return lk.release(args[1])
    if verb == "status":
        return lk.status()
    if verb == "break":
        reason = " ".join(args[1:])
        if not reason:
            print("usage: editor_lock.py break <reason>")
            return 64
        return lk.brk(reason)
    print(USAGE)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
