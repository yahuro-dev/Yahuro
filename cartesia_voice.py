"""Cartesia text-to-speech (optional cloud voice).

Configuration (YH-012): values come from the environment, matching
``.env.example`` / README instructions:

- ``CARTESIA_API_KEY``  -- required to use Cartesia at all
- ``CARTESIA_VOICE_ID`` -- your Cartesia voice id

For convenience a local ``.env`` file beside this module is read first
(existing environment variables win). On Windows, the per-user registry
``Environment`` key is kept as a final fallback so older setups that
stored ``CARTESIA_API_KEY`` there keep working.
"""

import io
import json
import os
import re
import urllib.request
import wave

_ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def _load_dotenv(path=_ENV_FILE):
    """Load KEY=VALUE lines from a local .env without overriding the env."""
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value:
            os.environ.setdefault(key, value)


def _setting(name):
    _load_dotenv()
    value = os.environ.get(name, "").strip()
    if value:
        return value
    # Windows fallback: HKCU\Environment (where older Yahuro setups kept it).
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            return str(winreg.QueryValueEx(key, name)[0]).strip()
    except Exception:
        return ""


def synth(text):
    token = _setting("CARTESIA_API_KEY")
    voice_id = _setting("CARTESIA_VOICE_ID")
    if not token:
        raise RuntimeError(
            "CARTESIA_API_KEY is not set. Add it to .env (see .env.example) "
            "or set it in your environment."
        )
    if not voice_id or voice_id == "YOUR_VOICE_ID":
        raise RuntimeError(
            "CARTESIA_VOICE_ID is not set. Add your Cartesia voice id to "
            ".env (see .env.example) or set it in your environment."
        )
    payload = dict(
        model_id="sonic-3",
        transcript=text,
        voice=dict(mode="id", id=voice_id),
        language="hi" if re.search(r"[\u0900-\u097f]", text) else "en",
        output_format=dict(
            container="wav", encoding="pcm_s16le", sample_rate=24000
        ),
    )
    req = urllib.request.Request(
        "https://api.cartesia.ai/tts/bytes",
        json.dumps(payload).encode(),
        {
            "Authorization": "Bearer " + token,
            "Cartesia-Version": "2026-08-14",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=8) as response:
        data = response.read(16000000)
    with wave.open(io.BytesIO(data)) as wav:
        if not wav.getnframes():
            raise ValueError("Empty audio")
    return data
