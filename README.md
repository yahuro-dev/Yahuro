# Yahuro

Yahuro is a personal AI-assistant project (JARVIS-inspired) that combines voice interaction, a local AI model, desktop automation and smart-home control. It is an independent learning project, built one small, tested step at a time, with a local-first design: the core brain runs on the user's own computer, and keyed cloud services are optional helpers, never a requirement. Some keyless voice and live-data features still use the internet when they run — see [Privacy, plainly](#privacy-plainly).

![Yahuro dashboard](dashboard.png)

**Built for low-end devices, fully editable.** Yahuro's custom V2 brain is a 3B model quantized to about 1.9 GB, designed to run on an ordinary laptop with 8 GB RAM and no dedicated GPU. Every part is yours to change: retrain the model on your own dataset, swap voices, add tools, or restyle the dashboard. The local brain can answer offline; the default speech and live-data features need the internet unless you replace them with offline alternatives. No subscription is required for the core assistant.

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
- Memories and logs are stored on the user's machine and can be viewed and deleted; if the optional Voyage embedding key is configured, memory text is sent to Voyage to compute embeddings (see [Privacy, plainly](#privacy-plainly)).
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

1. Install 64-bit Python 3.11 or 3.12 (setup enforces this) and Ollama.
2. Create a virtual environment and install the voice/automation libraries (`pip install -r requirements.txt`, which includes PyAudio for the microphone).
3. **Start with the base model first** — the custom V2 GGUF is not in this repo yet: `ollama pull qwen2.5:3b`, then, if you do not already have a `yahuro-v2` model, alias the base model to the name the code expects: `ollama cp qwen2.5:3b yahuro-v2`. Later, when you have the fine-tuned GGUF, replace that alias by creating the real model from the provided Modelfile.
4. Copy `.env.example` to `.env` and add your own API keys for the optional cloud services (for Cartesia, both `CARTESIA_API_KEY` and `CARTESIA_VOICE_ID`). Never commit `.env`.
5. Run the dashboard entry point.

On Windows you can instead run `setup.bat`, which checks the Python version, installs dependencies, pulls the base model, aliases it as above only if `yahuro-v2` does not already exist, and creates `.env`. If any step fails it reports the error and exits non-zero instead of claiming success.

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
ollama pull qwen2.5:3b
ollama cp qwen2.5:3b yahuro-v2
python yahuro_dashboard.py
```

Start with the base model above: the custom yahuro-v2 GGUF model file is not in this repo yet, so the `ollama cp` line aliases the base `qwen2.5:3b` model to the `yahuro-v2` name the code expects (skip that line if you already have a real `yahuro-v2` model — it would overwrite it). When you have the GGUF, place yahuro-v2-Q4_K_M.gguf beside the Modelfile and run `ollama create yahuro-v2 -f Modelfile` to replace the alias with the fine-tuned model. Alternatively, set MODEL in yahuro.py to any Ollama model you have (for example qwen2.5:3b).

Requires 64-bit Python 3.11 or 3.12.

## Privacy, plainly

The Ollama brain, dashboard, desktop actions and local voices (Piper/pyttsx3, when used) run on your machine, and memories/logs are stored locally.

**Having no keys in `.env` does not mean nothing leaves your machine.** Some default features are keyless but online, and they send data out whenever they run:

- **Google speech recognition** (`recognize_google`, the fallback when Deepgram is not configured): your recorded speech audio is sent to Google to transcribe.
- **Edge TTS** (the fallback voice): the reply text is sent to Microsoft's Edge speech service to synthesize.
- **Live tools** (weather, news, gold/silver, currency, Wikipedia, web search): your query terms are sent to those public APIs/sites.

- **Sentry error reporting (opt-in, OFF by default):** nothing is sent unless you set `YAHURO_TELEMETRY=1`. When enabled, unhandled errors (stack trace, OS/Python version — no conversations, memories, or audio) go to the Yahuro Sentry project so bugs get fixed faster. Error monitoring sponsored by [Sentry](https://sentry.io/for/open-source/).

Keyed cloud features send data only when you add keys and they run: Gemini/OpenRouter (questions), Deepgram (speech audio), Cartesia (reply text for voice synthesis), Voyage (memory embedding text).

For a fully offline run, disconnect from the internet: the local model still answers, but the online speech/live features above will fail or fall back to local voices, and live data will be unavailable.

## 📞 Talk to Yahuro on a phone call (Retell AI)

Yahuro can also answer **phone calls** through [Retell AI](https://www.retellai.com/).
Call the number and she picks up: *"Hi sir, I'm your AI agent... so what's
your question?"* — then answers come from the AI, in a natural voice, from
any phone, anywhere.

Plainly: this is an **optional Retell AI integration**. Of the voice-agent
platforms we tested, Retell was the cheapest per minute and the best
compatible with Yahuro's setup, which is why it's the recommended route for
the phone-call feature. You bring your own Retell account and API key;
Retell's pricing and credits are Retell's, not included in Yahuro. There is
no public demo number yet — you set up your own Retell agent with Yahuro's
persona/prompt, and the call feature is yours.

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
