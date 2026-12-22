"""Todash: open a console window on the box's own screen, in the sandbox, as this user."""
import os, shutil, subprocess
from .sandbox import Refused

TERMS = [("x-terminal-emulator", ["-e"]), ("gnome-terminal", ["--"]), ("konsole", ["-e"]),
         ("xfce4-terminal", ["-x"]), ("xterm", ["-e"])]

def find_terminal(which=shutil.which):
    for name, flag in TERMS:
        path = which(name)
        if path:
            return path, flag
    return None, None

def command(sb, language, script=None):
    if language == "python":
        py = str(sb.ensure_venv())
        return [py, "-i"] + ([str(script)] if script else [])
    if language == "node":
        node = sb.node_bin() / "node"
        if not node.exists():
            raise Refused("install Node.js in the sandbox first")
        return [str(node)] + (["-i", "-e", "require(%r)" % str(script)] if script else [])
    raise Refused("Todash speaks python or node")

def open_console(sb, conf, language, project=None, script=None, ticket=None, which=shutil.which, popen=subprocess.Popen):
    term, flag = find_terminal(which)
    if not term:
        raise Refused("no terminal emulator found on this machine")
    if not conf.get("display"):
        raise Refused("no screen configured (set display in config)")
    from .cli import display_up
    if not display_up(conf["display"]) and popen is subprocess.Popen:
        raise Refused("no desktop answers on %s; Todash needs a running desktop session" % conf["display"])
    cwd = sb.project(project) if project else sb.root
    if script:
        script = sb.inside(script, cwd)
    argv = [term] + flag + command(sb, language, script)
    env = sb.env()
    env["DISPLAY"] = conf["display"]
    if conf.get("xauthority"):
        env["XAUTHORITY"] = conf["xauthority"]
    popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    sb.log(ticket=ticket, action="todash", language=language, project=project, script=str(script) if script else None)
    return "Todash %s console opened on %s" % (language, conf["display"])
