#!/usr/bin/env python3
r"""relaunch.py: quit the Unreal editor cleanly, relaunch it without Live Coding, and optionally wait for its MCP server.

Needs:  Python 3.8+, standard library only; Unreal Engine 5 (taken on 5.8) on Windows or macOS.
Fits:   after a C++ build, or whenever an agent needs a fresh editor session; the editor lock is held around it.
Taken:  28 Oct 2026.

    python relaunch.py [--project PATH] [--port N] [--wait-mcp] [--save-hook "CMD"] [--log PATH] [--dry-run]

  1. If an editor is running: run --save-hook first if one is given (whatever saves your dirty packages, for
     example a remote-execution call into the editor), then ask the editor to quit (Windows: taskkill without /F,
     a close request; macOS: an AppleScript quit), and after 90 s kill it. Then wait 12 s.
  2. Kill a lingering CrashReportClient: after a crash one can hold the editor's port.
  3. Relaunch the editor on the project with -NoLiveCoding and Live Coding turned off in the same command line,
     plus -ModelContextProtocolPort=<port> unless the port is the default 8000.
  4. With --wait-mcp, poll the MCP initialize endpoint (POST http://127.0.0.1:<port>/mcp) until it answers 200.

Why no Live Coding: a running editor's Live Coding session holds a mutex named for the engine's shared
UnrealEditor executable, and UnrealBuildTool then refuses every Editor-target build of that engine, from any
checkout ("Unable to build while Live Coding is active"). When agents build in worktrees beside a live editor,
nobody hot-reloads: builds go through build_check.py. On 5.8 the -NoLiveCoding flag alone still spawned the Live
Coding console; the -ini line is what turns it off.

Without --wait-mcp it exits 0 once the editor is launched. With it: MCP_UP port <port> after ~<n>s, exit 0;
BIND_FAILED on <port> (the log says the HTTP listener could not bind, after 40 s) exit 4; not up after 8 min exit 3.

Env:  UE_ROOT       the engine root (default: the Epic launcher's folder, as in build_check.py)
      PAE_PROJECT   the project folder, or the .uproject itself (default for --project)
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

IS_WIN = sys.platform == "win32"
DEFAULT_UE = (os.path.join(os.environ.get("ProgramFiles") or "Program Files", "Epic Games", "UE_5.8") if IS_WIN
              else "/Users/Shared/Epic Games/UE_5.8")
UE_ROOT = os.environ.get("UE_ROOT") or DEFAULT_UE
NO_LIVE_CODING = ["-NoLiveCoding",
                  "-ini:EditorPerProjectUserSettings:[/Script/LiveCoding.LiveCodingSettings]:bEnabled=False"]


def find_uproject(arg):
    p = arg or os.environ.get("PAE_PROJECT") or os.getcwd()
    p = os.path.abspath(p)
    if p.lower().endswith(".uproject"):
        return p
    found = sorted(glob.glob(os.path.join(p, "*.uproject")))
    if len(found) != 1:
        raise SystemExit("expected one .uproject under %s, found %d: pass --project" % (p, len(found)))
    return found[0]


def running(image):
    """Is a process with this name (UnrealEditor, CrashReportClient) up?"""
    if IS_WIN:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s.exe" % image, "/NH"],
                             capture_output=True, text=True, errors="replace").stdout
        return ("%s.exe" % image).lower() in out.lower()
    return subprocess.run(["pgrep", "-x", image], capture_output=True).returncode == 0


def kill(image, force):
    if IS_WIN:
        cmd = ["taskkill"] + (["/F"] if force else []) + ["/IM", "%s.exe" % image]
    else:
        cmd = ["pkill"] + (["-9"] if force else []) + ["-x", image]
    return subprocess.run(cmd, capture_output=True).returncode == 0


def mcp_up(port):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                                  "clientInfo": {"name": "probe", "version": "0"}}}).encode()
    req = urllib.request.Request("http://127.0.0.1:%d/mcp" % port, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    try:
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def log_has(log, text):
    try:
        with open(log, encoding="utf-8", errors="replace") as f:
            return text in f.read()
    except OSError:
        return False


def launch_cmd(uproject, port):
    args = [uproject] + NO_LIVE_CODING
    if port != 8000:
        args.append("-ModelContextProtocolPort=%d" % port)
    if IS_WIN:
        return [os.path.join(UE_ROOT, "Engine", "Binaries", "Win64", "UnrealEditor.exe")] + args
    app = os.path.join(UE_ROOT, "Engine", "Binaries", "Mac", "UnrealEditor.app")
    return ["open", "-a", app, "--args"] + args


def launch(cmd, cwd):
    if IS_WIN:
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        subprocess.Popen(cmd, cwd=cwd, creationflags=flags, close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.run(cmd)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Quit, relaunch without Live Coding, optionally wait for MCP.")
    ap.add_argument("--project", help="the project folder or .uproject (default: $PAE_PROJECT, else the current folder)")
    ap.add_argument("--port", type=int, default=8000, help="the editor's MCP port (default 8000)")
    ap.add_argument("--wait-mcp", action="store_true", help="wait until the MCP server answers")
    ap.add_argument("--save-hook", help="a command run before the quit, to save dirty packages")
    ap.add_argument("--log", help="the editor log, for the bind check (default <project>/Saved/Logs/<Name>.log)")
    ap.add_argument("--dry-run", action="store_true", help="print what would run and change nothing")
    a = ap.parse_args(argv)

    uproject = find_uproject(a.project)
    root = os.path.dirname(uproject)
    name = os.path.splitext(os.path.basename(uproject))[0]
    log = a.log or os.path.join(root, "Saved", "Logs", name + ".log")
    cmd = launch_cmd(uproject, a.port)
    if a.dry_run:
        print("editor running: %s" % running("UnrealEditor"))
        if a.save_hook:
            print("would run the save hook: %s" % a.save_hook)
        print("would launch: %s" % subprocess.list2cmdline(cmd))
        print("would %swait for MCP on %d" % ("" if a.wait_mcp else "not ", a.port))
        return 0

    if running("UnrealEditor"):
        if a.save_hook:
            print("== save hook ==", flush=True)
            subprocess.run(a.save_hook, shell=True)
        print("== quitting editor ==", flush=True)
        if IS_WIN:
            kill("UnrealEditor", force=False)  # a close request: the editor's own quit path
        else:
            subprocess.run(["osascript", "-e", 'tell application "UnrealEditor" to quit'])
        n = 0
        while running("UnrealEditor"):
            n += 1
            if n > 90:
                print("editor still running after 90 s, killing", flush=True)
                kill("UnrealEditor", force=True)
                time.sleep(3)
                break
            time.sleep(1)
        print("editor exited after %ds" % n, flush=True)
        time.sleep(12)
    for c in (["CrashReportClient", "CrashReportClientEditor"] if IS_WIN else ["CrashReportClient"]):
        if running(c) and kill(c, force=IS_WIN):
            print("killed a lingering %s" % c)
    time.sleep(1)
    print("== relaunching editor (MCP port %d) ==" % a.port, flush=True)
    launch(cmd, root)
    if not a.wait_mcp:
        print("LAUNCHED")
        return 0
    time.sleep(20)
    n = 20
    while not mcp_up(a.port):
        if n > 40 and log_has(log, "unable to bind to 127.0.0.1:%d" % a.port):
            print("BIND_FAILED on %d" % a.port)
            return 4
        n += 5
        if n > 480:
            print("MCP not up after 8 min")
            return 3
        time.sleep(5)
    print("MCP_UP port %d after ~%ds" % (a.port, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
