import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from .paths import history_path, last_asr_text_path, last_result_path, state_path


@dataclass
class RecordingState:
    pid: int
    wav_path: Path
    started_at: float

    @classmethod
    def from_dict(cls, data):
        return cls(
            pid=int(data["pid"]),
            wav_path=Path(data["wav_path"]).expanduser(),
            started_at=float(data["started_at"]),
        )

    def to_dict(self):
        return {
            "pid": self.pid,
            "wav_path": str(self.wav_path),
            "started_at": self.started_at,
        }

    def elapsed_seconds(self):
        return max(0.0, time.time() - self.started_at)


def _atomic_write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(str(tmp_path), str(path))


def load_recording_state():
    path = state_path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return RecordingState.from_dict(data)
    except (OSError, ValueError, KeyError, TypeError):
        clear_recording_state()
        return None


def save_recording_state(state):
    payload = json.dumps(state.to_dict(), ensure_ascii=False, indent=2)
    _atomic_write_text(state_path(), payload + "\n")


def clear_recording_state():
    try:
        state_path().unlink()
    except FileNotFoundError:
        pass


def pid_is_running(pid):
    if pid <= 0:
        return False
    proc_stat = Path("/proc") / str(pid) / "stat"
    if proc_stat.exists():
        try:
            parts = proc_stat.read_text(encoding="utf-8", errors="replace").split()
            if len(parts) >= 3 and parts[2] == "Z":
                return False
        except OSError:
            pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def save_last_asr(text, audio_path):
    now = time.time()
    result = {
        "kind": "asr",
        "created_at": now,
        "audio_path": str(audio_path),
        "text": text,
    }
    _atomic_write_text(last_result_path(), json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    _atomic_write_text(last_asr_text_path(), text.rstrip() + "\n")
    append_history(result)


def save_text_result(kind, source_text, output_text):
    result = {
        "kind": kind,
        "created_at": time.time(),
        "source_text": source_text,
        "text": output_text,
    }
    _atomic_write_text(last_result_path(), json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    append_history(result)


def append_history(result):
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(result, ensure_ascii=False) + "\n")
