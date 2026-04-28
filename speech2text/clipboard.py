import shutil
import subprocess

from .errors import ExternalToolError


def _run(args, input_text=None):
    try:
        return subprocess.run(
            args,
            input=input_text,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            check=True,
        )
    except FileNotFoundError:
        raise ExternalToolError("Clipboard command not found: " + args[0])
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip()
        detail = ": " + stderr if stderr else ""
        raise ExternalToolError("Clipboard command failed" + detail)
    except subprocess.TimeoutExpired:
        raise ExternalToolError("Clipboard command timed out")


def read_text():
    if shutil.which("xclip"):
        result = _run(["xclip", "-selection", "clipboard", "-o"])
        return result.stdout
    if shutil.which("wl-paste"):
        result = _run(["wl-paste", "--no-newline"])
        return result.stdout
    raise ExternalToolError("Install xclip for X11 or wl-clipboard for Wayland.")


def write_text(text):
    if shutil.which("xclip"):
        _run(["xclip", "-selection", "clipboard"], input_text=text)
        return
    if shutil.which("wl-copy"):
        _run(["wl-copy"], input_text=text)
        return
    raise ExternalToolError("Install xclip for X11 or wl-clipboard for Wayland.")
