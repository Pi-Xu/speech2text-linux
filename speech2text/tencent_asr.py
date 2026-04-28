import base64
import json
import os
import uuid
from pathlib import Path

from .errors import ConfigError, S2TError


def recognize_wav(path):
    secret_id = os.environ.get("TENCENTCLOUD_SECRET_ID")
    secret_key = os.environ.get("TENCENTCLOUD_SECRET_KEY")
    token = os.environ.get("TENCENTCLOUD_TOKEN")
    if not secret_id or not secret_key:
        raise ConfigError(
            "Set TENCENTCLOUD_SECRET_ID and TENCENTCLOUD_SECRET_KEY before using Tencent ASR."
        )

    try:
        from tencentcloud.common import credential
        from tencentcloud.common.profile.client_profile import ClientProfile
        from tencentcloud.common.profile.http_profile import HttpProfile
        from tencentcloud.asr.v20190614 import asr_client, models
    except ImportError as exc:
        raise ConfigError(
            "Tencent Cloud SDK is not installed. Run: python3 -m pip install -e ."
        ) from exc

    audio_path = Path(path).expanduser()
    data = audio_path.read_bytes()

    cred = credential.Credential(secret_id, secret_key, token) if token else credential.Credential(secret_id, secret_key)
    http_profile = HttpProfile()
    http_profile.endpoint = os.environ.get("TENCENT_ASR_ENDPOINT", "asr.tencentcloudapi.com")
    client_profile = ClientProfile()
    client_profile.httpProfile = http_profile
    client = asr_client.AsrClient(
        cred,
        os.environ.get("TENCENTCLOUD_REGION", "ap-guangzhou"),
        client_profile,
    )

    req = models.SentenceRecognitionRequest()
    params = {
        "ProjectId": 0,
        "SubServiceType": 2,
        "EngSerViceType": os.environ.get("TENCENT_ASR_ENGINE", "16k_zh-PY"),
        "SourceType": 1,
        "VoiceFormat": "wav",
        "UsrAudioKey": os.environ.get("TENCENT_ASR_USER_AUDIO_KEY", str(uuid.uuid4())),
        "Data": base64.b64encode(data).decode("ascii"),
        "DataLen": len(data),
        "FilterDirty": _int_env("TENCENT_ASR_FILTER_DIRTY", 0),
        "FilterModal": _int_env("TENCENT_ASR_FILTER_MODAL", 1),
        "FilterPunc": _int_env("TENCENT_ASR_FILTER_PUNC", 0),
        "ConvertNumMode": _int_env("TENCENT_ASR_CONVERT_NUM_MODE", 1),
    }
    req.from_json_string(json.dumps(params))
    try:
        response = client.SentenceRecognition(req)
    except Exception as exc:
        raise S2TError("Tencent ASR request failed: " + str(exc)) from exc

    payload = json.loads(response.to_json_string())
    result = (payload.get("Result") or "").strip()
    if not result:
        raise S2TError("Tencent ASR returned an empty result: " + json.dumps(payload, ensure_ascii=False))
    return result


def _int_env(name, default):
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        raise ConfigError(name + " must be an integer.")
