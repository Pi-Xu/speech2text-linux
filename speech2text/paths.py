import os
from pathlib import Path


APP_NAME = "speech2text"


def cache_dir():
    override = os.environ.get("S2T_CACHE_DIR")
    if override:
        path = Path(override).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path

    path = Path("/tmp") / ("%s-%s" % (APP_NAME, os.getuid()))
    path.mkdir(parents=True, exist_ok=True)
    return path


def recordings_dir():
    path = cache_dir() / "recordings"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir():
    path = cache_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def state_path():
    return cache_dir() / "state.json"


def last_result_path():
    return cache_dir() / "last_result.json"


def last_asr_text_path():
    return cache_dir() / "last_asr.txt"


def history_path():
    return cache_dir() / "history.jsonl"
