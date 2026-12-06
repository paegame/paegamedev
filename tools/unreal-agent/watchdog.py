#!/usr/bin/env python3
r"""watchdog.py: wake the coordinator when the agents look stalled: no file under their folders has changed for a while.

Needs:  Python 3.8+, standard library only; any OS.
Fits:   started in the background by the coordinating agent whenever other agents run; it costs nothing while they
        are healthy and ends (which is what wakes the coordinator) only on a stall or after its time is up.
Taken:  6 Dec 2026 (a port of a shell script used on the project since late November).

    python watchdog.py [--quiet-minutes 45] [--every 300] [--hours 12] [--depth 3] DIR [DIR ...]

Every --every seconds it looks for any file or folder under the DIRs (down to --depth levels) changed in the last
--quiet-minutes. If none has, it prints one line and exits 0:

    STALL Sat 14:05: no file changed in 45 minutes under: <the dirs>

After --hours without a stall it prints `WATCHDOG ENDED after 12 hours without a stall` and exits 0 too: start it
again if agents are still running. A DIR that does not exist is skipped (and said once at the start).

Why it exists. A coordinating agent runs only when something wakes it: a message, or a background task ending.
When a whole session pauses (a usage limit, a harness stall), every agent in it stops at once and nothing inside
it can notice; one such pause went six hours unseen. A process that sleeps and exits on silence is the cheapest
thing that can notice from outside the agents' own turns: run it as a background task, and its exit is the
notice. Point it at the folders the agents write as they work (their scratch folders, the engine-slot folder,
the source they edit), not at logs something else keeps touching.

Two rules from using it:
  * Edit the list of folders by stopping it and starting it again. (The shell version read its own script as it
    ran, so an edit in place broke it hours later at the shifted end of the file.)
  * On a status question, read the newest file times yourself as well: the watchdog only speaks on a stall.
"""
import argparse
import os
import sys
import time


def newest_within(dirs, depth, since):
    """True as soon as any entry under dirs (to depth levels) was modified at or after `since`."""
    for d in dirs:
        base = os.path.abspath(d).rstrip(os.sep).count(os.sep)
        for root, dns, fns in os.walk(d):
            level = root.rstrip(os.sep).count(os.sep) - base
            if level >= depth:
                dns[:] = []
            for name in dns + fns:
                try:
                    if os.path.getmtime(os.path.join(root, name)) >= since:
                        return True
                except OSError:
                    pass
    return False


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Exit with one line when no file under the folders has changed lately.")
    ap.add_argument("dirs", nargs="+", help="folders the agents write as they work")
    ap.add_argument("--quiet-minutes", type=float, default=45, help="silence that counts as a stall (default 45)")
    ap.add_argument("--every", type=float, default=300, help="seconds between looks (default 300)")
    ap.add_argument("--hours", type=float, default=12, help="end quietly after this long (default 12)")
    ap.add_argument("--depth", type=int, default=3, help="how deep under each folder to look (default 3)")
    a = ap.parse_args(argv)

    missing = [d for d in a.dirs if not os.path.isdir(d)]
    if missing:
        print("watchdog: not there (skipped): %s" % ", ".join(missing), flush=True)
    dirs = [d for d in a.dirs if os.path.isdir(d)]
    if not dirs:
        print("watchdog: none of the folders exists")
        return 64
    end = time.time() + a.hours * 3600
    while time.time() < end:
        time.sleep(min(a.every, max(0.0, end - time.time())))
        if not newest_within(dirs, a.depth, time.time() - a.quiet_minutes * 60):
            print("STALL %s: no file changed in %g minutes under: %s"
                  % (time.strftime("%a %H:%M"), a.quiet_minutes, " ".join(dirs)), flush=True)
            return 0
    print("WATCHDOG ENDED after %g hours without a stall: %s" % (a.hours, time.strftime("%a %H:%M")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
