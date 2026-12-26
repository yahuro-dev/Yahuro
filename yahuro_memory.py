"""Long-term memory for Yahuro using Voyage AI embeddings.
Key: VOYAGE_API_KEY in .env. Memories saved locally in memories.jsonl
with embeddings; recall finds the most relevant ones for each question.
200M free tokens = effectively years of memory.
"""
import json, math, os
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, "memories.jsonl")
MODEL = "voyage-3-lite"

def _key():
    k = os.environ.get("VOYAGE_API_KEY", "").strip()
    if k: return k
    try:
        with open(os.path.join(HERE, ".env"), encoding="utf-8") as env_file:
            for line in env_file:
                if line.strip().startswith("VOYAGE_API_KEY="):
                    return line.strip().split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""

def _embed(texts, input_type):
    key = _key()
    if not key:
        return None
    try:
        r = requests.post("https://api.voyageai.com/v1/embeddings",
                          headers={"Authorization": f"Bearer {key}",
                                   "Content-Type": "application/json"},
                          json={"input": texts, "model": MODEL,
                                "input_type": input_type}, timeout=15)
        r.raise_for_status()
        data = r.json()["data"]
        if not isinstance(data, list) or len(data) != len(texts):
            raise ValueError("embedding count mismatch")
        # Honour the API index field instead of assuming response order.
        vectors = [d["embedding"] for d in sorted(data, key=lambda d: d.get("index", 0))]
        dimensions = {len(v) for v in vectors if isinstance(v, list)}
        if len(dimensions) != 1 or 0 in dimensions:
            raise ValueError("inconsistent embedding dimensions")
        for vector in vectors:
            if not isinstance(vector, list) or any(
                    isinstance(x, bool) or not isinstance(x, (int, float))
                    or not math.isfinite(x) for x in vector):
                raise ValueError("invalid embedding values")
        return vectors
    except Exception as error:
        print("[Voyage]", type(error).__name__, flush=True)
        return None

def remember(text):
    vec = _embed([text], "document")
    if not vec:
        return
    with open(STORE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"text": text, "vec": vec[0]},
                           ensure_ascii=False) + "\n")

def recall(question, top=3):
    if not os.path.exists(STORE):
        return []
    qv = _embed([question], "query")
    if not qv:
        return []
    qv = qv[0]
    scored = []
    with open(STORE, encoding="utf-8") as store_file:
        lines = store_file.readlines()
    for line in lines:
        try:
            item = json.loads(line)
            v = item["vec"]
            # zip() would silently truncate a mismatched-dimension vector
            # (e.g. stored by a different model) and score it wrongly.
            if not isinstance(v, list) or len(v) != len(qv) or not qv:
                continue
            if not isinstance(item.get("text"), str):
                continue
            if any(isinstance(x, bool) or not isinstance(x, (int, float))
                   or not math.isfinite(x) for x in v):
                continue
            dot = sum(a*b for a, b in zip(qv, v))
            norm = math.sqrt(sum(a*a for a in qv)) * math.sqrt(sum(b*b for b in v))
            scored.append((dot / norm if norm else 0, item["text"]))
        except Exception:
            continue
    scored.sort(reverse=True)
    return [t for score, t in scored[:top] if score > 0.45]
