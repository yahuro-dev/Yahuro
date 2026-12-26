"""Live tools for Yahuro — free, no keys: time, calculator, weather,
Wikipedia, currency. Returns answer text or None."""
import ast, math, operator, re
from datetime import datetime
import requests

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}

MAX_EXPR_LEN = 100
MAX_NODES = 50
MAX_ABS_VALUE = 1e15
MAX_EXPONENT = 1000

def _bounded(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("unsupported value")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite result")
    if abs(value) > MAX_ABS_VALUE:
        raise ValueError("result too large")
    return value

def _calc(expr):
    if len(expr) > MAX_EXPR_LEN:
        raise ValueError("expression too long")
    tree = ast.parse(expr, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ValueError("expression too complex")
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant):
            return _bounded(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = ev(node.operand)
            return _bounded(-value if isinstance(node.op, ast.USub) else value)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow):
                # Reject before computing: 9**9**9 must never be evaluated.
                if abs(right) > MAX_EXPONENT:
                    raise ValueError("exponent too large")
                if left < 0 and not float(right).is_integer():
                    raise ValueError("complex result")
                if left not in (0, 1, -1) and right > 0:
                    # log10(|result|) estimate guards huge integer powers.
                    if right * math.log10(abs(left)) > 15:
                        raise ValueError("result too large")
                if left == 0 and right < 0:
                    raise ValueError("division by zero")
            return _bounded(OPS[type(node.op)](left, right))
        raise ValueError("unsupported operation")
    return ev(tree)

def handle(question):
    q = question.lower().strip()
    # Time / date
    if re.search(r"\b(time|date|day|tarikh|samay)\b", q) and \
       re.search(r"\b(what|today|now|current|aaj|abhi|kya)\b", q):
        now = datetime.now()
        return (f"Sir, it is {now.strftime('%I:%M %p')} on "
                f"{now.strftime('%A, %d %B %Y')}.")
    # Calculator
    m = re.search(r"(?:calculate|what is|kitna hota hai)?\s*"
                  r"(-?[\d][\d\s\.\+\-\*/\(\)%\^]*[\d\)%])\s*(?:=|\?|$)", q)
    if m and re.search(r"[\+\-\*/%^]", m.group(1).strip("-")):
        expr = m.group(1).replace("^", "**")
        expr = re.sub(r"%(?=\s*(?:$|\)))", "/100", expr)  # trailing % = percent
        try:
            val = _calc(expr)
            return f"Sir, that is {val:g}."
        except Exception:
            return "Sir, I could not calculate that safely; it may be too large or invalid."
    # Weather (wttr.in, free) -- explicit query only, not any mention.
    if re.search(r"\b(?:weather|mausam)\b", q) and re.search(
            r"\b(?:what|how|check|tell|show|current|today|aaj|abhi|kaisa|in|at|of)\b", q) \
            and not re.search(r"\b(?:poem|story|song|explain|meaning|history)\b", q):
        place = re.sub(r".*\b(?:in|at|of)\s+", "", q).strip(" ?") \
            if re.search(r"\b(?:in|at|of)\s+\w", q) else ""
        try:
            r = requests.get(f"https://wttr.in/{place}?format=j1",
                             timeout=10).json()
            c = r["current_condition"][0]
            area = r["nearest_area"][0]["areaName"][0]["value"]
            return (f"Sir, in {area} it is {c['temp_C']} degrees, "
                    f"{c['weatherDesc'][0]['value'].lower()}, "
                    f"humidity {c['humidity']} percent.")
        except Exception:
            return "Sir, I could not retrieve reliable weather information right now."
    # Currency conversion (destination currency is honoured).
    _currencies = {
        "usd": "USD", "dollar": "USD", "dollars": "USD",
        "inr": "INR", "rupee": "INR", "rupees": "INR", "rs": "INR",
        "eur": "EUR", "euro": "EUR", "euros": "EUR",
        "gbp": "GBP", "pound": "GBP", "pounds": "GBP",
        "aed": "AED", "dirham": "AED", "dirhams": "AED",
        "jpy": "JPY", "yen": "JPY",
        "aud": "AUD", "cad": "CAD", "sgd": "SGD", "cny": "CNY", "yuan": "CNY",
    }
    _names = {"USD": "dollars", "INR": "rupees", "EUR": "euros",
              "GBP": "pounds", "AED": "dirhams", "JPY": "yen",
              "AUD": "Australian dollars", "CAD": "Canadian dollars",
              "SGD": "Singapore dollars", "CNY": "yuan"}
    _cur_alt = "|".join(sorted(_currencies, key=len, reverse=True))
    m = re.search(r"([\d,]+(?:\.\d+)?)\s*(" + _cur_alt + r")\s+"
                  r"(?:to|in|mein|into)\s+(" + _cur_alt + r")\b", q)
    if m:
        amt = float(m.group(1).replace(",", ""))
        src, dst = _currencies[m.group(2)], _currencies[m.group(3)]
        if not math.isfinite(amt) or amt < 0:
            return "Sir, please give a valid amount to convert."
        if src == dst:
            return f"Sir, {amt:g} {_names[src]} is {amt:g} {_names[dst]}."
        try:
            rate = requests.get(
                "https://api.frankfurter.dev/v1/latest",
                params={"base": src, "symbols": dst}, timeout=10).json()["rates"][dst]
            if not isinstance(rate, (int, float)) or not math.isfinite(rate) or rate <= 0:
                raise ValueError("invalid rate")
            return (f"Sir, {amt:g} {_names[src]} is about "
                    f"{amt * rate:,.2f} {_names[dst]}.")
        except Exception:
            return "Sir, I could not retrieve a reliable exchange rate right now."
    # Wikipedia facts
    m = re.match(r"(?:who is|what is|tell me about|explain)\s+(.+?)\??$", q)
    if m and len(m.group(1).split()) <= 5:
        try:
            title = m.group(1).strip().replace(" ", "_")
            r = requests.get(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}",
                timeout=10, headers={"User-Agent": "Yahuro/1.0"})
            if r.ok:
                extract = r.json().get("extract", "")
                if extract:
                    first = re.split(r"(?<=[.!?])\s+", extract)[:2]
                    return "Sir, " + " ".join(first)
        except Exception:
            pass
    return None

# --- Extra advancements: news, battery, system ---
import xml.etree.ElementTree as ET

def _news():
    try:
        r = requests.get("https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en",
                         timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        items = ET.fromstring(r.content).findall(".//item")[:3]
        heads = [i.findtext("title", "").rsplit(" - ", 1)[0] for i in items]
        if heads:
            return "Sir, top headlines: " + ". ".join(heads) + "."
    except Exception:
        pass
    return None

def _battery():
    try:
        import psutil
        b = psutil.sensors_battery()
        if b:
            state = "charging" if b.power_plugged else "on battery"
            return f"Sir, battery is {int(b.percent)} percent, {state}."
    except Exception:
        pass
    return None

_orig_handle = handle

_NEWS_QUERY = re.compile(
    r"\b(?:latest|today'?s|current|breaking|top)\s+(?:news|headlines)\b"
    r"|^\s*(?:the\s+)?(?:news|headlines|khabar)\s*(?:please)?[?.!]?$"
    r"|\b(?:tell|read|show|give)(?:\s+me)?\s+(?:the\s+)?(?:news|headlines|khabar)\b"
    r"|\bwhat(?:'s| is) (?:the )?(?:latest )?(?:news|happening today)\b"
    r"|\baaj ki khabar\b")
_BATTERY_QUERY = re.compile(
    r"\b(?:check|show|tell)(?:\s+me)?\s+(?:the\s+)?battery\b"
    r"|\bbattery\s+(?:level|percentage|percent|status|charge)\b"
    r"|\bhow much (?:battery|charge)\b"
    r"|\bwhat(?:'s| is) (?:the |my )?battery\b"
    r"|\bbattery kitni\b")

def handle(question):
    q = question.lower().strip()
    # A mere mention ("remind me to buy a battery", "write a poem about
    # the news") must not hijack the request into a live lookup.
    if _NEWS_QUERY.search(q):
        return _news() or "Sir, I could not retrieve reliable headlines right now."
    if _BATTERY_QUERY.search(q):
        return _battery() or "Sir, I could not read the battery level right now."
    return _orig_handle(question)
