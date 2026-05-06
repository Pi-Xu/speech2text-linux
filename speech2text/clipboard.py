import shutil
import subprocess

from .errors import ExternalToolError

CLIPBOARD_TIMEOUT_SECONDS = 10
XCLIP_WRITE_SETTLE_SECONDS = 0.5


def _run(args, input_text=None, timeout=CLIPBOARD_TIMEOUT_SECONDS):
    try:
        return subprocess.run(
            args,
            input=input_text,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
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


def _read_xclip_text(timeout=CLIPBOARD_TIMEOUT_SECONDS):
    result = _run(["xclip", "-selection", "clipboard", "-o"], timeout=timeout)
    return result.stdout


def read_text():
    if shutil.which("xclip"):
        return _read_xclip_text()
    if shutil.which("wl-paste"):
        result = _run(["wl-paste", "--no-newline"])
        return result.stdout
    raise ExternalToolError("Install xclip for X11 or wl-clipboard for Wayland.")


def _write_xclip_text(text):
    exe = shutil.which("xclip")
    try:
        proc = subprocess.Popen(
            [exe, "-selection", "clipboard"],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
    except OSError as exc:
        raise ExternalToolError("Clipboard command failed: " + str(exc))

    try:
        _, stderr = proc.communicate(text, timeout=XCLIP_WRITE_SETTLE_SECONDS)
    except subprocess.TimeoutExpired:
        # xclip normally stays alive as the X11 clipboard owner after reading stdin.
        return None

    if proc.returncode != 0:
        detail = ": " + stderr.strip() if stderr and stderr.strip() else ""
        raise ExternalToolError("Clipboard command failed" + detail)
    return None


def write_text(text):
    if shutil.which("xclip"):
        return _write_xclip_text(text)
    if shutil.which("wl-copy"):
        _run(["wl-copy"], input_text=text)
        return None
    raise ExternalToolError("Install xclip for X11 or wl-clipboard for Wayland.")
