# Yahuro

Yahuro is a personal AI-assistant project (JARVIS-inspired) that combines voice interaction, a local AI model, desktop automation and smart-home control. It is an independent learning project, built one small, tested step at a time, with a local-first design: the core brain runs on the user's own computer, and cloud services are optional helpers, never a requirement.

![Yahuro dashboard](dashboard.png)

**Built for low-end devices, fully editable.** Yahuro's custom V2 brain is a 3B model quantized to about 1.9 GB, designed to run on an ordinary laptop with 8 GB RAM and no dedicated GPU. Every part is yours to change: retrain the model on your own dataset, swap voices, add tools, restyle the dashboard, or run it completely offline. No subscription is required for the core assistant.

## Current status

**Stage:** Phase 5 – custom local model, persistent memory, live tools and a full voice pipeline.

What works today (tested on Windows 11):

- **Custom local brain (Yahuro V2):** a Qwen2.5-3B model fine-tuned with QLoRA on a curated assistant dataset, exported to GGUF and run locally through Ollama. Answers offline, emits clean JSON tool calls, and is honest about live data it cannot know instead of inventing numbers.
- **Online teacher (optional):** when internet is available, hard questions can go to a cloud model; every answer is logged locally as training data, so the local model keeps learning from real use. Offline, the local brain answers alone.
- **Voice pipeline:** wake-word detection ("Hey Yahuro"), speech-to-text (faster-whisper), text-to-speech with a custom voice, and a voice-to-voice mode. A push-to-talk fallback and a text chat are always available.
- **Persistent memory** — a SQLite store of facts, preferences and past conversations that survives restarts, with search and summaries.
- **Live tools:** web search, weather, news, time/date, system information, file and app launching, reminders and notes, with a tool-call loop that feeds results back into the model.
- **Desktop app:** a local dashboard with chat, voice status, memory view, system stats and settings. It auto-starts the local model server and opens in the browser.

## Try it

**Easiest — Windows installer:** download the latest `Yahuro-Setup` from the Releases page and run it. It is a self-contained install (no Python needed): double-click the Yahuro shortcut and the dashboard opens. The first run downloads the local model (about 1.9 GB), then it works offline.

**From source (developers):**

```bash
git clone https://github.com/monstergamingym-droid/Yahuro.git
cd Yahuro
# Windows: double-click install.bat (one-click setup), then start.bat
```

The installer sets up a virtual environment, installs dependencies, installs Ollama and pulls the model. See `docs/` for manual setup and configuration.

## System requirements

- Windows 10/11 (the dashboard and brain also run on Linux/macOS from source; voice and automation are Windows-first)
- 8 GB RAM minimum (16 GB recommended for smooth voice + model together)
- About 6 GB free disk space (app, voice models and the local brain)
- No dedicated GPU required — the model is quantized to run on CPU
- Microphone and speakers for voice features (text-only use needs neither)

## How it works

```text
You (voice or text)
  -> wake word / push-to-talk -> speech-to-text
  -> Yahuro brain (local Yahuro V2 model via Ollama)
       -> memory (SQLite) + live tools (web, weather, system, files)
       -> optional online teacher for hard questions (logged for training)
  -> reply -> text-to-speech + dashboard
```

Everything runs on your machine. The only network calls are the ones you enable: live tools (search/weather/news) and the optional online teacher.

## Training the brain

Yahuro V2 is trained in the open: the dataset, training notebook and evaluation live in `training/`. The recipe is QLoRA fine-tuning of a 2.5–3B base model on assistant-style conversations with tool calls, then GGUF export for Ollama. Retraining on your own data is a documented, repeatable step — see `training/README.md`.

## Roadmap

- Smarter memory: automatic fact extraction and long-term summaries
- More tools: calendar, email, smart-home devices
- Faster voice: lower-latency streaming speech in and out
- Packaging: signed installer, auto-update, ready-to-run model bundle
- A bigger brain when hardware allows, with the same local-first design

## Why build it this way

Most assistants send everything to the cloud. Yahuro explores the opposite: a capable assistant that lives on your own computer, remembers what you teach it, and keeps working when the internet does not. Cloud help is a teacher, not a landlord.

## What is coming next

The next milestones are a signed public installer with a first-run setup wizard, a no-GPU performance pass so the voice pipeline feels instant on modest laptops, and a public demo video. Contributions, issues and ideas are welcome.

## Performance notes

On a typical 8 GB RAM laptop with no dedicated GPU, expect roughly:

- Model load on first start: 5–15 seconds (instant after that, it stays warm)
- Short text answer: 5–30 seconds depending on length
- Voice round trip (speak, think, reply): 10–30 seconds
- Memory search and tool calls: under a second each
- Idle footprint: about 2–5% CPU and 1–2 GB RAM with the model loaded

These numbers come from local testing.
