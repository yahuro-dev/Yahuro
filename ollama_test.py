import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:1.5b"

def ask_ai(question):
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are Yahuro, a helpful voice assistant. Answer in one or two short sentences, in plain text with no lists or formatting.",
            },
            {"role": "user", "content": question},
        ],
        "stream": False,
    }
    response = requests.post(OLLAMA_URL, json=payload, timeout=120)
    response.raise_for_status()
    return response.json()["message"]["content"]

print(ask_ai("What is the speed of light?"))