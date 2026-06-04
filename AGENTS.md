# Aether — Local-First AI Desktop Agent

A privacy-focused AI assistant that runs entirely offline, with full PC control capabilities.

## Quick Start

```bash
./run.sh           # Auto-detect backend (Ollama vs LM Studio)
./run.sh ollama    # Force Ollama
./run.sh lm-studio # Force LM Studio
```

Requires: Ollama or LM Studio running with at least one model loaded.

## Backend Selection

- **Ollama** (default): `http://localhost:11434` — native Ollama API
- **LM Studio**: `http://localhost:1234` — OpenAI-compatible API
- Auto-detected at startup if one is running; otherwise defaults to Ollama
- Override with `AETHER_LLM_BACKEND=lm_studio` env var or `./run.sh lm-studio`

## Architecture

```
src/aether/
├── main.py           # Entry point — launches PyQt6 UI + system tray
├── config.py         # Pydantic settings (llm_backend, ollama_host, lm_studio_host, etc.)
├── core/
│   ├── agent.py      # ReAct loop: goal → tools → observe → loop/finish
│   ├── tools.py      # ToolSpec/ToolLibrary registry
│   └── context.py    # System context (active window, clipboard, OS info)
├── llm/
│   └── client.py     # LLMClient ABC + OllamaClient + LmStudioClient + factory
├── memory/
│   └── store.py      # SQLite + ChromaDB (long-term/semantic recall)
├── tools/
│   ├── factory.py    # All 22 tool registrations
│   ├── screenshot.py # Screen capture (import + mss fallback), vision, OCR
│   ├── system.py     # File I/O, clipboard, shell (sandboxed)
│   ├── mouse.py      # Mouse/keyboard via ydotool/wtype + pyautogui fallback
│   ├── browser.py    # Playwright browser automation
│   └── voice.py      # STT (faster-whisper) + TTS (piper)
└── ui/
    ├── window.py     # Floating chat overlay, voice button, system tray
    └── overlay.py    # Visual highlight overlay for click targets
```

## Features

- 22 tools: screenshot, vision, OCR, mouse, keyboard, file, clipboard, shell, browser, voice
- ReAct agent loop with native function calling (Ollama + OpenAI-compatible)
- 4 permission tiers: read-only, sandboxed, supervised, autonomous
- Persistent conversation memory (SQLite + ChromaDB)
- Visual highlight overlay for click targets
- Voice recording + TTS (optional deps)
- System tray icon with mode switching
- Wayland support (ydotool/wtype/evdev + pyautogui fallback)

## Models

Configure in `src/aether/config.py` or via env vars:
- Text: `qwen2.5:7b` (Ollama) or any model loaded in LM Studio
- Vision: `llava:7b` or `qwen2-vl`
- STT: `base` (faster-whisper, optional)
- TTS: `piper` (piper-tts, optional)

**Note:** When using LM Studio, `text_model` should match the model name loaded in LM Studio (e.g., `qwen2.5-7b-instruct`).
