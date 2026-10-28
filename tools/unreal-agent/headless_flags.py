#!/usr/bin/env python3
r"""headless_flags.py: the -ini overrides every headless Unreal launch carries, so it never steals the live editor's lane.

Needs:  Python 3.8+, standard library only; Unreal Engine 5 with the ModelContextProtocol and Python Script plugins.
Fits:   any script that boots the project without a window (-game -nullrhi, -game -RenderOffScreen, -run=...) while
        an editor is open on the same machine and agents drive that editor over its MCP server.
Taken:  28 Oct 2026.

    from headless_flags import NO_MCP, NO_REMOTE, HEADLESS     # HEADLESS is the two as a list
    python headless_flags.py                                    # print them, one a line
    python headless_flags.py --example                          # print a whole headless command line

Why each one:

NO_MCP     When a project's per-user editor settings auto-start the engine's MCP server (bAutoStartServer=True on
           ModelContextProtocolSettings, port 8000 by default), a -game boot of UnrealEditor-Cmd reads the same
           settings and starts a server of its own on the same port. The agents' calls meant for the editor are
           then answered by the headless boot: wrong world, wrong answers, and nothing in the logs says so.
           The override turns the auto-start off for that one process only. A commandlet (-run=...) is already
           skipped by the engine, but carrying the flag everywhere keeps the rule to one line instead of a case.
NO_REMOTE  No Python remote execution: otherwise a second listener joins the multicast group the editor's Python
           tools discover editors on, and a tool may pick the headless process instead of the editor.

Not for a launch of the full editor (that one IS the MCP server; see relaunch.py).

The -ini:<File>:[<Section>]:<Key>=<Value> form overrides one config value for one process without touching any
.ini file on disk, so nothing has to be put back afterwards.
"""
import os
import sys

NO_MCP = ("-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]"
          ":bAutoStartServer=False")
NO_REMOTE = "-ini:Engine:[/Script/PythonScriptPlugin.PythonScriptPluginSettings]:bRemoteExecution=False"
HEADLESS = [NO_MCP, NO_REMOTE]


def example():
    """A headless -game boot of the project in $PAE_PROJECT with the engine in $UE_ROOT (placeholders otherwise)."""
    ue = os.environ.get("UE_ROOT", "<UE_ROOT>")
    proj = os.environ.get("PAE_PROJECT", "<project folder>")
    exe = os.path.join(ue, "Engine", "Binaries", "Win64" if sys.platform == "win32" else "Mac", "UnrealEditor-Cmd")
    return [exe, os.path.join(proj, "<Name>.uproject"), "-game", "-nullrhi", "-unattended", "-nosplash"] + HEADLESS


if __name__ == "__main__":
    if "--example" in sys.argv:
        print(" ".join('"%s"' % a if " " in a else a for a in example()))
    elif len(sys.argv) > 1:
        print(__doc__)
    else:
        for flag in HEADLESS:
            print(flag)
