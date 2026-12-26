"""Gemini online brain + evolution log for Yahuro.
Key: GEMINI_API_KEY environment variable or .env file beside this file.
Never hardcode the key here.
Every Gemini answer is logged to evolution_log.jsonl — that log becomes
training data for V3, so Yahuro literally learns from her online teacher.
"""
import json, math, os, re, time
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

_METAL_WORDS = {'gold': 'XAU', 'sona': 'XAU', 'silver': 'XAG', 'chandi': 'XAG'}

def metal_symbols(question):
    """Symbols only for an explicit metal-price question, not any mention.

    "Tell me a story about a gold ring" or "silver lining" must not hijack
    the conversation into a live-rate lookup.
    """
    q = ' ' + re.sub(r'[^a-z0-9 ]+', ' ', question.lower()) + ' '
    q = re.sub(r'\s+', ' ', q)
    found = []
    for word, symbol in _METAL_WORDS.items():
        near_price = re.search(
            rf'\b{word}\b(?:\s+\w+){{0,3}}?\s+(?:price|rate|bhav|bhaw|kitna|per\s+(?:gram|10\s*grams?|kg|kilogram))\b', q)
        price_of = re.search(rf'\b(?:price|rate|bhav|bhaw)\s+(?:of\s+)?{word}\b', q)
        hinglish = re.search(rf'\b{word}\b.*\b(?:kitna|bhav|bhaw)\b', q)
        if (near_price or price_of or hinglish) and symbol not in found:
            found.append(symbol)
    return found

def needs_live_data(question):
    """True only when answering requires current, externally verified data."""
    q = ' ' + re.sub(r'[^a-z0-9 ]+', ' ', question.lower()) + ' '
    q = re.sub(r'\s+', ' ', q)
    if metal_symbols(question):
        return True
    patterns = (
        r'\b(?:current|latest|live|today|aaj|abhi)\b.{0,40}\b(?:price|rate|weather|news|score|petrol|diesel|bitcoin|stock|exchange)\b',
        r'\b(?:price|rate|weather|news|score|petrol|diesel|bitcoin|stock|exchange)\b.{0,40}\b(?:current|latest|live|today|aaj|abhi)\b',
        r'\b(?:what is|whats|tell me|check|show me)\b.{0,30}\b(?:weather|latest news|bitcoin price|petrol price|diesel price|exchange rate)\b',
        r'\b(?:weather in|latest news|news headlines|live score|match score)\b',
    )
    return any(re.search(pattern, q) for pattern in patterns)

_LIVE_UNAVAILABLE = ("Sir, I could not verify that live information right now, "
                     "so I will not guess. Please try again in a moment.")

def live_metal(question):
    """Real live gold/silver rate, free APIs, no key. Returns text or None."""
    symbols = metal_symbols(question)
    if not symbols:
        return None
    try:
        usd_inr = requests.get(
            "https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR",
            timeout=10).json()["rates"]["INR"]
        if not isinstance(usd_inr, (int, float)) or not math.isfinite(usd_inr) or usd_inr <= 0:
            raise ValueError('invalid exchange rate')
        answers = []
        for symbol in symbols:
            metal = requests.get(f"https://api.gold-api.com/price/{symbol}",
                                 timeout=10).json()
            price = metal["price"]
            if not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
                raise ValueError('invalid metal price')
            per_gram_inr = price * usd_inr / 31.1034768
            if symbol == "XAU":
                answers.append(f"live gold is about Rs {per_gram_inr*10:,.0f} per 10 grams, 24-carat")
            else:
                answers.append(f"live silver is about Rs {per_gram_inr*1000:,.0f} per kilogram. Local rates may differ slightly")
        return "Sir, " + "; ".join(answers) + "."
    except Exception as error:
        print("[LiveMetal]", type(error).__name__, flush=True)
        return None

def ask(question, system_prompt, history=None):
    """Return Gemini answer text, or None if unavailable/offline."""
    live = live_metal(question)
    if live:
        return live
    live_needed = needs_live_data(question)
    key = _key()
    if not key:
        # Never let the offline model invent a current price/score/news item.
        return _LIVE_UNAVAILABLE if live_needed else None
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
    live_note = (" This needs live/current information. Use Google Search "
                 "grounding and give the actual current answer with the date."
                 if live_needed else "")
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
            if live_needed:
                # A plain retry would be ungrounded and could invent live data.
                print("[Gemini] grounding blocked", r.status_code,
                      "- not retrying a live question without search", flush=True)
                return _LIVE_UNAVAILABLE
            # Grounding may be quota-blocked on free tier; retry plain only
            # for questions that do not need current information.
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
        return _LIVE_UNAVAILABLE if live_needed else None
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
    return answer or (_LIVE_UNAVAILABLE if live_needed else None)
