# \# Yahuro

# 

# Yahuro is a personal AI-assistant project (JARVIS-inspired) that combines voice interaction, a local AI model, and, over time, desktop automation and smart-home control. It is an independent learning project, built one small, tested step at a time.

# 

# \## Current status

# 

# \*\*Stage:\*\* Phase 2 - local AI brain connected to the voice loop.

# 

# What works today (tested on Windows 11):

# \- Listens through the microphone and converts speech to text.

# \- Sends the question to a local AI model (Qwen 2.5 1.5B, run by Ollama) on the same computer.

# \- Speaks the answer aloud.

# \- Says "stop", "exit", "quit" or "goodbye" to shut down.

# \- If Ollama is not running, Yahuro says so instead of crashing.

# 

# \## Known limitations

# 

# \- Speech recognition uses Google's online service, so it needs an internet connection. Only the AI model is local so far.

# \- No memory yet: each question is answered on its own.

# \- The 1.5B model is small and can give wrong or weak answers.

# \- No desktop automation, smart-home or CCTV features yet. These are planned, not implemented.

# 

# \## How it works

# 

# 1\. `speech\_recognition` captures microphone audio and returns text.

# 2\. `requests` sends the text to Ollama's local API at `http://localhost:11434`.

# 3\. `pyttsx3` speaks the reply.

# 

# \## Setup (Windows)

# 

# 1\. Install Python 3.12.

# 2\. Create and activate a virtual environment:

# &#x20;  ```cmd

# &#x20;  python -m venv .venv

# &#x20;  .venv\\Scripts\\activate

# &#x20;  ```

# 3\. Install the libraries:

# &#x20;  ```cmd

# &#x20;  pip install SpeechRecognition PyAudio pyttsx3 requests

# &#x20;  ```

# 4\. Install Ollama and download the model:

# &#x20;  ```cmd

# &#x20;  winget install -e --id Ollama.Ollama

# &#x20;  ollama pull qwen2.5:1.5b

# &#x20;  ```

# 5\. Run Yahuro:

# &#x20;  ```cmd

# &#x20;  python yahuro.py

# &#x20;  ```

# 

# `ollama\_test.py` is a small script that tests the connection to the local model without using the microphone.

# 

# \## Roadmap

# 

# 1\. Voice engine (done: microphone, speech recognition, text-to-speech, command loop)

# 2\. Local AI brain (done: Ollama + Qwen connected to the voice loop)

# 3\. Conversation context and persistent local memory, with a way to view and delete memories

# 4\. Windows automation, with confirmation before sensitive actions

# 5\. Smart-home integration (lights, fans, AC, TV, PC) and read-only CCTV/NVR awareness

# 6\. Offline speech-to-text and text-to-speech

# 

# \## Development principles

# 

# \- Start with a small, working feature before adding complexity.

# \- Require user confirmation before actions that affect devices, files, or accounts.

# \- Keep credentials and API keys out of source control.

# \- Prefer free, open-source and local-first tools.

# \- Document setup steps, limitations, and testing.

