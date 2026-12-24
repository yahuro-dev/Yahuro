# Yahuro

Yahuro is a personal AI-assistant project (JARVIS-inspired) that combines voice interaction, a local AI model, desktop automation and smart-home control. It is an independent learning project, built one small, tested step at a time, with a local-first design: the core brain runs on the user's own computer, and cloud services are optional helpers, never a requirement.

![Yahuro dashboard](dashboard.png)

**Built for low-end devices, fully editable.** Yahuro's custom V2 brain is a 3B model quantized to about 1.9 GB, designed to run on an ordinary laptop with 8 GB RAM and no dedicated GPU. Every part is yours to change: retrain the model on your own dataset, swap voices, add tools, restyle the dashboard, or run it completely offline. No subscription is required for the core assistant.

## Current status

**Stage:** Phase 5 - custom local model, persistent memory, live tools and a full voice pipeline.

What works today (tested on Windows 11):

- **Custom local brain (Yahuro V2):** a Qwen2.5-3B model fine-tuned with QLoRA on a curated assistant dataset, exported to GGUF and run locally through Ollama. Answers offline, emits clean JSON tool calls, and is honest about live data it cannot know instead of inventing numbers.
- **Online teacher (optional):** when internet is available, hard questions can go to a cloud model; every answer is logged locally as training data, so the local model keeps learning from real use. Offline, the local brain answers alone.
- **Persistent memory:** a SQLite store of facts and conversation summaries that survives restarts. Relevant memories are recalled automatically before each reply, so the assistant remembers names, preferences and past topics.
- **Live tools:** a tool router that detects when a question needs real data and calls the right tool - current time/date, calculator, weather, news headlines, gold/silver rates, currency conversion and web search - then answers from the tool result instead of guessing.
- **Voice pipeline:** wake-word standby (ignores everything until called), cloud speech-to-text with a keyboard push-to-talk fallback, sentence-by-sentence text-to-speech replies, and barge-in so you can interrupt a long answer.
- **Desktop automation:** open/close apps and websites by voice, control volume, and run common system actions, with confirmation gates in code for anything sensitive or destructive.
- **Dashboard UI:** a desktop dashboard with live voice state (standby/listening/thinking/speaking), a text input box, conversation history, memory viewer and system status panels.
- **Smart-home hooks:** ESP32-based light/fan control in progress, designed to be driven by the same tool router as the desktop actions.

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
