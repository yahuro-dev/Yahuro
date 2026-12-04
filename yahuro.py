import requests
import speech_recognition as sr
import pyttsx3

# ---------- Settings ----------
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:1.5b"
SYSTEM_PROMPT = (
    "You are Yahuro, a helpful voice assistant. "
    "Answer in one or two short sentences, in plain text with no lists or formatting."
)
EXIT_WORDS = ["stop", "exit", "quit", "goodbye"]
MAX_HISTORY_MESSAGES = 12  # 6 question-and-answer pairs

# ---------- Conversation memory (short-term) ----------
history = []

# ---------- Voice output ----------
def speak(text):
    print("Yahuro:", text)
    engine = pyttsx3.init()
    engine.setProperty("rate", 175)
    engine.setProperty("volume", 1.0)
    engine.say(text)
    engine.runAndWait()
    engine.stop()

# ---------- Voice input ----------
def listen():
    recognizer = sr.Recognizer()

    with sr.Microphone() as source:
        print("\nYahuro is listening...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        audio = recognizer.listen(source)

    try:
        text = recognizer.recognize_google(audio)
        print("You:", text)
        return text.lower()

    except sr.UnknownValueError:
        speak("Sorry, I could not understand that.")
    except sr.RequestError:
        speak("Speech recognition service is unavailable.")

    return ""

# ---------- AI brain ----------
def ask_ai(question):
    history.append({"role": "user", "content": question})

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += history[-MAX_HISTORY_MESSAGES:]

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        answer = response.json()["message"]["content"].strip()
    except requests.exceptions.RequestException:
        history.pop()  # remove the question that failed
        return "Sorry, I could not reach my local AI brain. Please check that Ollama is running."

    history.append({"role": "assistant", "content": answer})
    return answer

# ---------- Main loop ----------
speak("Hello! Yahuro is online.")

while True:
    command = listen()

    if command == "":
        continue

    if command.strip() in EXIT_WORDS:
        speak("Shutting down. Goodbye!")
        break

    answer = ask_ai(command)
    speak(answer)