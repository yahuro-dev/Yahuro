"""Live tools for Yahuro — free, no keys: time, calculator, weather,
Wikipedia, currency. Returns answer text or None."""
import ast, operator, re
from datetime import datetime
import requests

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}

def _calc(expr):
    def ev(node):
        if isinstance(node, ast.Expression): return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -ev(node.operand)
        raise ValueError
    return ev(ast.parse(expr, mode="eval"))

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
                  r"([\d][\d\s\.\+\-\*/\(\)%]*[\d\)])\s*(?:=|\?|$)", q)
    if m and re.search(r"[\+\-\*/%]", m.group(1)):
        try:
            val = _calc(m.group(1).replace("%", "/100"))
            return f"Sir, that is {val:g}."
        except Exception:
            pass
    # Weather (wttr.in, free)
    if "weather" in q or "mausam" in q:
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
            return None
    # Currency USD/INR etc.
    m = re.search(r"(\d+(?:\.\d+)?)\s*(usd|dollars?|inr|rupees?)\s*"
                  r"(?:to|in|mein)\s*(usd|dollars?|inr|rupees?)", q)
    if m:
        try:
            rate = requests.get(
                "https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR",
                timeout=10).json()["rates"]["INR"]
            amt = float(m.group(1))
            if m.group(2).startswith(("usd", "dollar")):
                return f"Sir, {amt:g} dollars is about Rs {amt*rate:,.0f}."
            return f"Sir, Rs {amt:g} is about {amt/rate:.2f} dollars."
        except Exception:
            return None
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
def handle(question):
    q = question.lower()
    if re.search(r"\b(news|headlines|khabar)\b", q):
        ans = _news()
        if ans: return ans
    if "battery" in q:
        ans = _battery()
        if ans: return ans
    return _orig_handle(question)
