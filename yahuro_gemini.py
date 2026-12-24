"""Gemini online brain + evolution log for Yahuro.
Key: GEMINI_API_KEY environment variable or .env file beside this file.
Never hardcode the key here.
Every Gemini answer is logged to evolution_log.jsonl — that log becomes
training data for V3, so Yahuro literally learns from her online teacher.
"""
import json, os, time
import requests

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evolution_log.jsonl")

def _key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if k:
        return k
    env = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        for line in open(env, encoding="utf-8"):
            if line.strip().startswith("GEMINI_API_KEY="):
                return line.strip().split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""

def available():
    return bool(_key())

def live_metal(question):
    """Real live gold/silver rate, free APIs, no key. Returns text or None."""
    q = question.lower()
    symbol = "XAU" if "gold" in q or "sona" in q else \
             "XAG" if "silver" in q or "chandi" in q else None
    if not symbol:
        return None
    try:
        metal = requests.get(f"https://api.gold-api.com/price/{symbol}",
                             timeout=10).json()
        usd_inr = requests.get(
            "https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR",
            timeout=10).json()["rates"]["INR"]
        per_gram_inr = metal["price"] * usd_inr / 31.1034768
        name = "Gold" if symbol == "XAU" else "Silver"
        if symbol == "XAU":
            return (f"Sir, live gold is about Rs {per_gram_inr*10:,.0f} "
                    f"per 10 grams, 24-carat.")
        return (f"Sir, live silver is about Rs {per_gram_inr*1000:,.0f} "
                f"per kilogram. Local rates may differ slightly.")
    except Exception as error:
        print("[LiveMetal]", type(error).__name__, flush=True)
        return None

def ask(question, system_prompt, history=None):
    """Return Gemini answer text, or None if unavailable/offline."""
    live = live_metal(question)
    if live:
        return live
    key = _key()
    if not key:
        return None
    try:
        import yahuro_memory
        memories = yahuro_memory.recall(question)
    except Exception:
        memories = []
    if memories:
        system_prompt += (" Relevant memories about sir: " +
                          "; ".join(memories))
    contents = []
    for m in (history or [])[-4:]:
        role = "model" if m.get("role") == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": m.get("content", "")}]})
    live_note = (" If this needs live/current information (prices, rates, "
                 "weather, news, scores), use Google Search grounding and "
                 "give the actual current answer with the date. Do not say "
                 "you lack real-time access when search is available.")
    contents.append({"role": "user", "parts": [{"text": question + live_note}]})
    payload = {"systemInstruction": {"parts": [{"text": system_prompt}]},
               "contents": contents,
               "tools": [{"google_search": {}}],
               "generationConfig": {"maxOutputTokens": 220, "temperature": 0.6}}
    try:
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json=payload, timeout=30)
        if r.status_code in (400, 403, 429):
            # Grounding may be quota-blocked on free tier; retry plain.
            print("[Gemini] grounding blocked", r.status_code,
                  "- retrying without search", flush=True)
            payload.pop("tools", None)
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json=payload, timeout=30)
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        answer = "".join(p.get("text", "") for p in parts).strip()
    except Exception as error:
        detail = ""
        resp = getattr(error, "response", None)
        if resp is not None:
            detail = f" {resp.status_code} {resp.text[:300]}"
        print("[Gemini]", type(error).__name__, detail, flush=True)
        return None
    if answer:
        try:
            import yahuro_memory
            yahuro_memory.remember(f"Sir asked: {question} | Yahuro: {answer}")
        except Exception:
            pass
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": int(time.time()), "q": question,
                                    "a": answer, "source": "gemini"},
                                   ensure_ascii=False) + "\n")
        except OSError:
            pass
    return answer or None
