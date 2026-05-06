import argparse
import os
import sys
import time
import traceback
from pathlib import Path

from . import __version__
from .audio import new_wav_path, start_recording, stop_recording, validate_for_sentence_asr
from .clipboard import read_text, write_text
from .deepseek import clean_text, summarize_text
from .errors import S2TError
from .notify import error as notify_error
from .notify import info
from .state import (
    RecordingState,
    clear_recording_state,
    load_recording_state,
    pid_is_running,
    save_last_asr,
    save_recording_state,
    save_text_result,
)
from .tencent_asr import recognize_wav


def build_parser():
    parser = argparse.ArgumentParser(prog="s2t", description="Linux speech-to-text helper.")
    parser.add_argument("--version", action="version", version="speech2text-linux " + __version__)
    parser.add_argument("--debug", action="store_true", help="show Python tracebacks for unexpected failures")

    subparsers = parser.add_subparsers(dest="command", required=True)

    record = subparsers.add_parser("record-toggle", help="toggle recording; stop uploads to Tencent ASR")
    record.set_defaults(func=cmd_record_toggle)

    status = subparsers.add_parser("status", help="show current recording state")
    status.set_defaults(func=cmd_status)

    transcribe = subparsers.add_parser("transcribe-file", help="transcribe an existing WAV file")
    transcribe.add_argument("wav_path", help="path to a WAV file")
    transcribe.add_argument("--no-copy", action="store_true", help="print result but do not write clipboard")
    transcribe.set_defaults(func=cmd_transcribe_file)

    clean = subparsers.add_parser("clean", help="clean clipboard text with DeepSeek")
    clean.set_defaults(func=cmd_clean)

    summary = subparsers.add_parser("summary", help="organize clipboard text with DeepSeek")
    summary.add_argument("--style", choices=["brief", "detailed"], default="brief")
    summary.set_defaults(func=cmd_summary)

    return parser


def cmd_record_toggle(args):
    state = load_recording_state()
    if state and pid_is_running(state.pid):
        _finish_recording(state)
        return 0
    if state:
        clear_recording_state()
    wav_path = new_wav_path()
    proc = start_recording(wav_path)
    try:
        save_recording_state(RecordingState(pid=proc.pid, wav_path=wav_path, started_at=time.time()))
    except Exception:
        stop_recording(proc.pid)
        raise
    info("Recording started. Press the same shortcut again to stop.")
    return 0


def _finish_recording(state):
    info("Stopping recording and sending audio to Tencent ASR...")
    stop_recording(state.pid)
    clear_recording_state()
    time.sleep(0.2)
    audio_info = validate_for_sentence_asr(state.wav_path)
    text = recognize_wav(state.wav_path)
    save_last_asr(text, state.wav_path)
    clipboard_warning = _try_write_text(text)
    if clipboard_warning:
        message = "ASR generated: %d chars, %.1fs, %.1f KB. Clipboard copy was not confirmed: %s" % (
            len(text),
            audio_info.duration_seconds,
            audio_info.size_bytes / 1024.0,
            clipboard_warning,
        )
    else:
        message = "ASR copied to clipboard: %d chars, %.1fs, %.1f KB" % (
            len(text),
            audio_info.duration_seconds,
            audio_info.size_bytes / 1024.0,
        )
    info(message)
    print(text)


def cmd_transcribe_file(args):
    wav_path = Path(args.wav_path).expanduser()
    validate_for_sentence_asr(wav_path)
    text = recognize_wav(wav_path)
    if not args.no_copy:
        save_last_asr(text, wav_path)
        clipboard_warning = _try_write_text(text)
        if clipboard_warning:
            info("ASR generated. Clipboard copy was not confirmed: " + clipboard_warning)
        else:
            info("ASR copied to clipboard.")
    print(text)
    return 0


def cmd_clean(args):
    source = read_text().strip()
    if not source:
        raise S2TError("Clipboard is empty.")
    info("Sending clipboard text to DeepSeek for cleanup...")
    result = clean_text(source)
    save_text_result("clean", source, result)
    clipboard_warning = _try_write_text(result)
    if clipboard_warning:
        info("Cleaned text generated. Clipboard copy was not confirmed: " + clipboard_warning)
    else:
        info("Cleaned text copied to clipboard.")
    print(result)
    return 0


def cmd_summary(args):
    source = read_text().strip()
    if not source:
        raise S2TError("Clipboard is empty.")
    info("Sending clipboard text to DeepSeek for " + args.style + " organization...")
    result = summarize_text(source, args.style)
    save_text_result("summary-" + args.style, source, result)
    clipboard_warning = _try_write_text(result)
    if clipboard_warning:
        info(
            args.style.capitalize()
            + " organized text generated. Clipboard copy was not confirmed: "
            + clipboard_warning
        )
    else:
        info(args.style.capitalize() + " organized text copied to clipboard.")
    print(result)
    return 0


def _try_write_text(text):
    try:
        return write_text(text)
    except S2TError as exc:
        return str(exc)


def cmd_status(args):
    state = load_recording_state()
    if state and pid_is_running(state.pid):
        print("recording: yes")
        print("pid: " + str(state.pid))
        print("wav_path: " + str(state.wav_path))
        print("elapsed_seconds: %.1f" % state.elapsed_seconds())
        return 0
    if state:
        print("recording: stale state found; clearing it")
        clear_recording_state()
        return 0
    print("recording: no")
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except S2TError as exc:
        notify_error(str(exc))
        return 2
    except KeyboardInterrupt:
        notify_error("Interrupted.")
        return 130
    except Exception as exc:
        if getattr(args, "debug", False) or os.environ.get("S2T_DEBUG"):
            traceback.print_exc()
        else:
            notify_error(str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
