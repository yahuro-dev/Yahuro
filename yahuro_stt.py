"""Accurate speech-to-text via Deepgram Nova (uses your Deepgram credits).
Key: DEEPGRAM_API_KEY in .env. Falls back to Google if unavailable.
Deepgram understands Indian English + Hinglish far better than Google free
or Whisper base, and knows custom words like Yahuro, Chrome, ChatGPT.
"""
import os, requests

KEYWORDS = ["Yahuro", "Chrome", "ChatGPT", "YouTube", "Instagram",
            "gold rate", "silver rate", "Lucknow"]

def _key():
    k = os.environ.get("DEEPGRAM_API_KEY", "").strip()
    if k: return k
    env = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        for line in open(env, encoding="utf-8"):
            if line.strip().startswith("DEEPGRAM_API_KEY="):
                return line.strip().split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""

def transcribe(wav_bytes):
    key = _key()
    if not key:
        return None
    try:
        params = {"model": "nova-2", "language": "en-IN",
                  "smart_format": "true", "punctuate": "true"}
        for kw in KEYWORDS:
            params.setdefault("keywords", []).append(kw)
        r = requests.post("https://api.deepgram.com/v1/listen",
                          params=params,
                          headers={"Authorization": f"Token {key}",
                                   "Content-Type": "audio/wav"},
                          data=wav_bytes, timeout=15)
        r.raise_for_status()
        alt = r.json()["results"]["channels"][0]["alternatives"][0]
        return alt.get("transcript", "").strip() or None
    except Exception as error:
        print("[Deepgram STT]", type(error).__name__, flush=True)
        return None
