# Yahuro

Yahuro is a personal AI-assistant project (JARVIS-inspired) that combines voice interaction, a local AI model, desktop automation and smart-home control. It is an independent learning project, built one small, tested step at a time, with a local-first design: the core brain runs on the user's own computer, and cloud services are optional helpers, never a requirement.

![Yahuro dashboard](dashboard.png)

**Built for low-end devices, fully editable.** Yahuro's custom V2 brain is a 3B model quantized to about 1.9 GB, designed to run on an ordinary laptop with 8 GB RAM and no dedicated GPU. Every part is yours to change: retrain the model on your own dataset, swap voices, add tools, restyle the dashboard, or run it completely offline. No subscription is required for the core assistant.

## Current status

**Stage:** Phase 5 - custom local model, persistent memory, live tools and a full voice pipeline.

What works today (tested on Windows 11):

- **Custom local brain (Yahuro V2):** a Qwen2.5-3B model fine-tuned with QLoRA on a curated assistant dataset, exported to GGUF and run locally through Ollama. Answers offline, emits clean JSON tool calls, and is honest about live data it cannot know instead of inventing numbers.
- **Online teacher (optional):** when internet is available, hard questions can go to a cloud model; every answer is logged locally as training data for the next model version. Offline, the local brain answers alone.
- **Persistent memory:** conversations are embedded and stored locally; relevant memories are recalled before answering, so the assistant remembers context across restarts.
- **Live tools:** current time/date, calculator, weather, news headlines, gold/silver rates, currency conversion, Wikipedia lookup and battery status, all through free public APIs.
- **Voice pipeline:** wake-word standby (ignores everything until called), cloud speech-to-text with keyword hints for names and commands, natural text-to-speech with an automatic offline voice fallback if the cloud voice ever expires or fails.
- **Desktop automation:** open/close apps and websites by voice, volume control, with confirmation gates in code before destructive actions such as shutdown.
- **Dashboard UI:** a desktop dashboard with voice state, text input and status panels.
- **Smart-home hooks:** ESP32-based light/fan control in progress.

## Safety and privacy principles

- No API keys, tokens, passwords or personal data in source control; secrets live in a local `.env` file that is git-ignored.
- Memories and logs stay on the user's machine and can be viewed and deleted.
- Destructive or sensitive actions require explicit confirmation enforced in code, not just in the model prompt.
- The assistant must say when it does not know live information instead of guessing.

## Architecture

1. Microphone audio is captured; in standby only wake words activate the assistant.
2. Speech-to-text converts the command to text (cloud STT with an offline fallback path).
3. A router decides: live tool, local model, or optional cloud teacher.
4. Relevant local memories are recalled and added to context.
5. The reply is spoken sentence-by-sentence so long answers start playing immediately.

## Setup (Windows)

`git clone https://github.com/yahuro-dev/Yahuro.git`

1. Install Python 3.12 and Ollama.
2. Create a virtual environment and install the voice/automation libraries.
3. Create a local Ollama model from the fine-tuned GGUF with the provided Modelfile, or pull a base Qwen model to start.
4. Copy `.env.example` to `.env` and add your own API keys for the optional cloud services. Never commit `.env`.
5. Run the dashboard entry point.

Detailed module-level setup lives with each component as it is published.

## Roadmap

1. Voice engine (done)
2. Local AI brain (done)
3. Custom fine-tuned model V1/V2 (done)
4. Persistent memory with recall (done)
5. Live tools and desktop automation with confirmation gates (done)
6. Smart-home integration: lights, fans, AC, TV (in progress)
7. Fully offline speech-to-text and text-to-speech
8. Model V3 trained on the evolution log plus targeted fixes
9. Room-level awareness: microphones, motion detection, greetings

## Development principles

- Start with a small, working feature before adding complexity.
- Local-first and free/open-source where possible; cloud credits are a bonus, never a dependency.
- Verify on the real machine before claiming a feature works.
- Document setup steps, limitations and testing.


## Quick start

```
git clone https://github.com/yahuro-dev/Yahuro.git
cd Yahuro
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
ollama create yahuro-v2 -f Modelfile
python yahuro_dashboard.py
```

The yahuro-v2 GGUF model file is not in this repo yet; place yahuro-v2-Q4_K_M.gguf beside the Modelfile before creating the model, or set MODEL in yahuro.py to any Ollama model you have (for example qwen2.5:3b).

## Privacy, plainly

The brain, dashboard, actions and Piper voice run locally. Optional cloud features send data out only when you add keys: Gemini (questions), Deepgram (speech), Cartesia (voice synthesis), Voyage (memory embeddings). With no keys in .env, nothing leaves your machine.

## Get Yahuro / support the project

- **Website:** https://yahuro-dev.github.io/Yahuro/
- **Packaged version ($19):** https://yahuro-dev.itch.io/yahuro
- **Star the repo** if Yahuro helps you — it helps others find the project.
- **AI voice tool in the toolkit — ElevenLabs:** https://try.elevenlabs.io/txwaoto70lf1
  Disclosure: that's an affiliate link, so I may earn a commission if you
  sign up through it, at no extra cost to you.

## Licence

MIT © Yash Singh. You may use, modify and share this code, including commercially, only if the copyright notice and this licence stay with it — credit to Yash Singh is required. Removing the name/notice removes your permission to use it.

<p>AI tools provided by <a href="https://free.ai/" rel="sponsored">Free.ai</a></p>
