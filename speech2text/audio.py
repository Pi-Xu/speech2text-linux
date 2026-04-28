import os
import shutil
import signal
import subprocess
import time
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .errors import ExternalToolError, S2TError
from .paths import logs_dir, recordings_dir
from .state import pid_is_running


DEFAULT_MAX_SECONDS = 60.0
DEFAULT_MAX_BYTES = 3 * 1024 * 1024


@dataclass
class WavInfo:
    path: Path
    size_bytes: int
    duration_seconds: float
    channels: int
    sample_rate: int
    sample_width: int


def _float_env(name, default):
    value = os.environ.get(name)
    if not value:
        return default
    try:
        return float(value)
    except ValueError:
        raise S2TError(name + " must be a number.")


def _int_env(name, default):
    value = os.environ.get(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        raise S2TError(name + " must be an integer.")


def max_seconds():
    return _float_env("S2T_MAX_SECONDS", DEFAULT_MAX_SECONDS)


def max_bytes():
    return _int_env("S2T_MAX_BYTES", DEFAULT_MAX_BYTES)


def new_wav_path():
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return recordings_dir() / ("recording-" + stamp + ".wav")


def start_recording(wav_path):
    arecord = shutil.which("arecord")
    if not arecord:
        raise ExternalToolError("arecord is required. Install it with: sudo apt install alsa-utils")
    wav_path = Path(wav_path).expanduser()
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir() / "arecord.log"
    log_handle = log_path.open("ab")
    args = [
        arecord,
        "-q",
        "-f",
        "S16_LE",
        "-c",
        "1",
        "-r",
        "16000",
        "-t",
        "wav",
        str(wav_path),
    ]
    try:
        proc = subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=log_handle,
            start_new_session=True,
        )
    except OSError as exc:
        raise ExternalToolError("Failed to start arecord: " + str(exc))
    finally:
        log_handle.close()

    time.sleep(0.15)
    if proc.poll() is not None:
        detail = _tail_text(log_path)
        suffix = "\n" + detail if detail else ""
        raise ExternalToolError("arecord exited immediately." + suffix)
    return proc


def stop_recording(pid, timeout_seconds=5.0):
    if not pid_is_running(pid):
        return
    try:
        os.kill(pid, signal.SIGINT)
    except ProcessLookupError:
        return
    _wait_until_stopped(pid, timeout_seconds)
    if pid_is_running(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        _wait_until_stopped(pid, 2.0)
    if pid_is_running(pid):
        raise ExternalToolError("Could not stop recording process " + str(pid) + ".")


def _wait_until_stopped(pid, timeout_seconds):
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if not pid_is_running(pid):
            return
        time.sleep(0.1)


def inspect_wav(path):
    path = Path(path).expanduser()
    if not path.exists():
        raise S2TError("Audio file does not exist: " + str(path))
    size = path.stat().st_size
    if size <= 44:
        raise S2TError("Audio file is empty or too small: " + str(path))
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            sample_rate = handle.getframerate()
            duration = frames / float(sample_rate) if sample_rate else 0.0
            return WavInfo(
                path=path,
                size_bytes=size,
                duration_seconds=duration,
                channels=handle.getnchannels(),
                sample_rate=sample_rate,
                sample_width=handle.getsampwidth(),
            )
    except wave.Error as exc:
        raise S2TError("Invalid WAV file: " + str(exc))


def validate_for_sentence_asr(path):
    info = inspect_wav(path)
    allowed_seconds = max_seconds()
    allowed_bytes = max_bytes()
    if info.duration_seconds > allowed_seconds:
        raise S2TError(
            "Tencent one-sentence ASR is limited to %.0f seconds; this file is %.1f seconds: %s"
            % (allowed_seconds, info.duration_seconds, info.path)
        )
    if info.size_bytes > allowed_bytes:
        raise S2TError(
            "Tencent one-sentence ASR is limited to %d bytes; this file is %d bytes: %s"
            % (allowed_bytes, info.size_bytes, info.path)
        )
    return info


def _tail_text(path, max_chars=1200):
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return text[-max_chars:].strip()
