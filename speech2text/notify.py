import os
import shutil
import subprocess
import sys


def notify(title, message):
    exe = shutil.which("notify-send")
    if not exe:
        return
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return
    try:
        subprocess.run(
            [exe, title, message],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return


def info(message):
    print(message)
    notify("speech2text", message)


def error(message):
    print("error: " + message, file=sys.stderr)
    notify("speech2text error", message)
