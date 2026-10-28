#!/usr/bin/env python3
r"""editor_state.py: is an editor up, is it in Play, is a build or a headless boot running? Ask before launching anything.

Needs:  Python 3.8+, standard library only; Windows (tasklist, PowerShell) or macOS/Linux (ps).
Fits:   before an agent launches, relaunches, builds or quits anything, and after an agent was stopped mid-run.
Taken:  28 Oct 2026.

    python editor_state.py [--log PATH] [--json]

It reads process names (and, for builds, command lines) and nothing else on the machine:

  editor     UnrealEditor                         a full editor (holds the MCP port, maybe a Live Coding session)
  headless   UnrealEditor-Cmd                     a -game or -run=... boot without a window
  build      UnrealBuildTool, or dotnet running UnrealBuildTool.dll
  live-coding LiveCodingConsole                   its mutex blocks every Editor-target build of the engine
  crash      CrashReportClient, CrashReportClientEditor   a lingering one can hold a port after a crash
  shaders    ShaderCompileWorker                  the editor is still compiling shaders

Play: with --log (default: the newest *.log in $PAE_PROJECT/Saved/Logs, if that is set) it reads the editor log and
says whether the last "Play in editor total start time" line has a "Shutting down PIE" line after it. That is a
heuristic from the log, so it says "Play: probably running" rather than a yes. Run inside the editor instead (through
its Python console or a remote-execution bridge) and it asks the editor itself: Play running, dirty packages.

Exit 0 always; --json prints one JSON object for a script to read.
"""
import glob
import json
import os
import re
import subprocess
import sys

IS_WIN = sys.platform == "win32"
KINDS = [("editor", ["UnrealEditor"]), ("headless", ["UnrealEditor-Cmd"]),
         ("build", ["UnrealBuildTool"]), ("live-coding", ["LiveCodingConsole"]),
         ("crash", ["CrashReportClient", "CrashReportClientEditor"]), ("shaders", ["ShaderCompileWorker"])]
PIE_START = "Play in editor total start time"
PIE_END = "Shutting down PIE"


def process_names():
    """Lower-case process names, without .exe."""
    if IS_WIN:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                             errors="replace").stdout
        names = [l.split('","', 1)[0].strip('"') for l in out.splitlines() if l.strip()]
    else:
        out = subprocess.run(["ps", "-axo", "comm"], capture_output=True, text=True, errors="replace").stdout
        names = [os.path.basename(l.strip()) for l in out.splitlines()[1:] if l.strip()]
    return [re.sub(r"\.exe$", "", n, flags=re.I).lower() for n in names]


def ubt_under_dotnet():
    """UE5 runs UnrealBuildTool as a .NET dll: look for it in dotnet's command lines."""
    try:
        if IS_WIN:
            cmd = ["powershell", "-NoProfile", "-Command",
                   "Get-CimInstance Win32_Process -Filter \"Name='dotnet.exe'\" | ForEach-Object { $_.CommandLine }"]
        else:
            cmd = ["ps", "-axo", "command"]
        out = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    return "unrealbuildtool.dll" in out.lower()


def default_log():
    proj = os.environ.get("PAE_PROJECT")
    if not proj:
        return None
    logs = [p for p in glob.glob(os.path.join(proj, "Saved", "Logs", "*.log")) if "backup" not in p.lower()]
    return max(logs, key=os.path.getmtime) if logs else None


def play_from_log(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return "unknown (no log)"
    s, e = text.rfind(PIE_START), text.rfind(PIE_END)
    if s < 0:
        return "not started in this log"
    return "probably running" if s > e else "stopped"


def in_editor():
    """Inside the editor's own Python: ask the editor."""
    import unreal  # noqa: F401  (only importable inside the editor)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    print("Play running:", les.is_in_play_in_editor())
    dirty_c = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    dirty_m = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    print("dirty content:", len(dirty_c), [p.get_name() for p in dirty_c][:12])
    print("dirty maps:", len(dirty_m), [p.get_name() for p in dirty_m][:6])


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    log = None
    if "--log" in argv:
        i = argv.index("--log")
        log = argv[i + 1] if i + 1 < len(argv) else None
    log = log or default_log()
    names = process_names()
    state = {}
    for kind, procs in KINDS:
        state[kind] = sum(names.count(p.lower()) for p in procs)
    if not state["build"]:
        dn = ubt_under_dotnet()
        state["build"] = 1 if dn else (0 if dn is not None else "unknown")
    state["play"] = play_from_log(log) if (log and state["editor"]) else ("no editor" if not state["editor"]
                                                                            else "unknown (no log given)")
    state["log"] = log
    if "--json" in argv:
        print(json.dumps(state))
        return 0
    for kind, _ in KINDS:
        print("%-12s %s" % (kind, state[kind]))
    print("%-12s %s" % ("play", state["play"]))
    if log:
        print("%-12s %s" % ("log", log))
    return 0


if __name__ == "__main__":
    try:
        import unreal  # noqa: F401
        in_editor()
    except ImportError:
        sys.exit(main(sys.argv))
