#!/usr/bin/env python3
r"""build_check.py: compile-check one target of an Unreal project and print one line a script can test.

Needs:  Python 3.8+, standard library only; an Unreal Engine 5 install (taken on 5.8) on Windows or macOS.
Fits:   after every merge and before any editor launch: a chain of commands tests for BUILD_EXIT=0.
Taken:  28 Oct 2026.

  python build_check.py [root] [target] [--dry-run]

  root     the project folder that holds exactly one .uproject. Empty or left out: $PAE_PROJECT, else the top
           of the git checkout you are in, else the current folder.
  target   <Name>Editor (the default: the editor, what Play-in-editor runs) or <Name> (the game, what a package
           is made from), where <Name> is the .uproject's file name. Any other target name is passed through.

Both, after every merge:   python build_check.py && python build_check.py "" MyGame
The editor compiling says nothing about the game: an editor-only call outside #if WITH_EDITOR builds for
the editor and fails for the game, so build both.

It writes only under <root>/Saved (the log), and refuses a root that sits inside the engine install (exit 64),
so a build never writes into the engine. Two builds at once collide on UnrealBuildTool's mutex: this waits
45 s and tries again, up to 27 tries (about twenty minutes), instead of failing.

  Windows:  <UE_ROOT>\Engine\Build\BatchFiles\Build.bat <target> Win64 Development -project=<uproject>
  macOS:    <UE_ROOT>/Engine/Build/BatchFiles/Mac/Build.sh <target> Mac Development -project=<uproject>

Env:  UE_ROOT       the engine root. Default: the Epic launcher's folder, C:\Program Files\Epic Games\UE_5.8 on
                    Windows, /Users/Shared/Epic Games/UE_5.8 on macOS.
      PAE_PROJECT   the default project root.

Prints BUILD_EXIT=<rc>  <target>  (log: <path>), then the log's error / Total time / Result lines.
Exit: the build's own exit code; 64 for a bad root or target. --dry-run prints the command and exits 0.
"""
import glob
import os
import re
import subprocess
import sys
import time

IS_WIN = sys.platform == "win32"
DEFAULT_UE = (r"C:\Program Files\Epic Games\UE_5.8" if IS_WIN else "/Users/Shared/Epic Games/UE_5.8")
UE_ROOT = os.environ.get("UE_ROOT") or DEFAULT_UE


def norm(p):
    return os.path.normcase(os.path.abspath(p))


def find_root(arg):
    if arg:
        return os.path.abspath(arg)
    if os.environ.get("PAE_PROJECT"):
        return os.path.abspath(os.environ["PAE_PROJECT"])
    try:
        return subprocess.check_output(["git", "rev-parse", "--show-toplevel"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return os.getcwd()


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    dry = "--dry-run" in argv
    pos = [a for a in argv[1:] if a != "--dry-run"]
    if pos and pos[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    root = find_root(pos[0] if pos else "")
    projects = sorted(glob.glob(os.path.join(root, "*.uproject")))
    if len(projects) != 1:
        print("expected one .uproject under %s, found %d" % (root, len(projects)))
        return 64
    uproject = projects[0]
    name = os.path.splitext(os.path.basename(uproject))[0]
    target = pos[1] if len(pos) > 1 and pos[1] else name + "Editor"

    r = norm(root)
    engine = norm(UE_ROOT)
    if r == engine or r.startswith(engine.rstrip(os.sep) + os.sep):
        print("refusing: that root is inside the engine install")
        return 64
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", target):
        print("not a target name: '%s'" % target)
        return 64

    log_name = "build_check.log" if target == name + "Editor" else (
        "build_check_game.log" if target == name else "build_check_%s.log" % target)
    log = os.path.join(root, "Saved", log_name)
    if IS_WIN:
        cmd = [os.path.join(UE_ROOT, "Engine", "Build", "BatchFiles", "Build.bat"),
               target, "Win64", "Development", "-project=%s" % uproject]
    else:
        cmd = [os.path.join(UE_ROOT, "Engine", "Build", "BatchFiles", "Mac", "Build.sh"),
               target, "Mac", "Development", "-project=%s" % uproject]
    if dry:
        print("would run: %s" % subprocess.list2cmdline(cmd))
        print("log: %s" % log)
        return 0
    if not os.path.isfile(cmd[0]):
        print("no build script at %s: set UE_ROOT to the engine root" % cmd[0])
        return 64
    os.makedirs(os.path.dirname(log), exist_ok=True)
    conflict = re.compile(r"ConflictingInstance|conflicting instance", re.I)
    tries = 0
    while True:
        tries += 1
        with open(log, "wb") as f:
            rc = subprocess.call(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        with open(log, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        if rc != 0 and conflict.search(text) and tries < 27:
            print("another build holds the UnrealBuildTool mutex (try %d): waiting 45 s" % tries, flush=True)
            time.sleep(45)
            continue
        break
    print("BUILD_EXIT=%d  %s  (log: %s)" % (rc, target, log))
    lines = [l for l in text.splitlines()
             if re.search(r"error|Total time|Result", l) and "warning: unused" not in l]
    for l in lines[-25:]:
        print(l)
    if rc != 0 and re.search(r"Live Coding is active", text, re.I):
        print("hint: a running editor's Live Coding session blocks every Editor-target build of this engine; "
              "close it, or launch editors with -NoLiveCoding (see relaunch.py)")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
