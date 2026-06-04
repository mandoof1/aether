# Aether — Local-First AI Desktop Agent

A privacy-focused AI assistant that runs entirely offline on your own machine, with full PC control capabilities. No cloud, no telemetry, no data leaving your computer.

## Features

- **23 tools**: screenshot, computer vision, OCR, mouse control, keyboard input (hotkeys + single keys), file I/O, clipboard, shell commands, browser automation, voice recording, text-to-speech
- **ReAct agent loop** with native function calling (OpenAI-compatible format)
- **Dual LLM backend**: works with both [Ollama](https://ollama.ai) and [LM Studio](https://lmstudio.ai)
- **Auto-detects models** — no manual model name configuration needed
- **4 permission tiers**: read-only → sandboxed → supervised → autonomous
- **Approval dialogs**: tools with `requires_approval` flag prompt the user before executing
- **`/freaky` command**: bypass all restrictions and approval dialogs for one message or persistent mode
- **Conversation continuity**: agent remembers context across messages in a session
- **Persistent memory**: SQLite conversation history + ChromaDB semantic search, injected into system prompt
- **Real-time streaming voice**: toggle recording, live transcription updates as you speak, auto-sends on silence
- **Real-time thinking display**: shows the model's reasoning, thoughts, and tool calls as they happen
- **Interrupt support**: press Escape or click the stop button to cancel any operation
- **Blocked commands**: dangerous shell commands (rm -rf /, fork bombs, etc.) blocked by default
- **Visual highlight overlay**: translucent highlight box for click targets
- **Voice recording + TTS**: optional speech-to-text (faster-whisper) and text-to-text-to-speech (piper/speech-dispatcher)
- **System tray integration**: permission mode switching, show/hide, quit
- **Wayland support**: uses ydotool/wtype/evdev with pyautogui fallback

## Quick Start

```bash
git clone https://github.com/mandoof1/aether.git
cd aether

./run.sh              # Auto-detect backend
./run.sh lmstudio     # Force LM Studio
./run.sh ollama       # Force Ollama
```

**Requirements:**
- Python 3.11+
- Either [Ollama](https://ollama.ai) or [LM Studio](https://lmstudio.ai) running locally with at least one model loaded
- Linux (primary target; Wayland & X11)

The first run creates a virtual environment and installs all dependencies automatically.

## Backend Selection

| Backend | Default Port | Auto-detected | Notes |
|---|---|---|---|
| Ollama | `http://localhost:11434` | ✅ | Native Ollama API |
| LM Studio | `http://localhost:1234` | ✅ | OpenAI-compatible API |

`./run.sh` without arguments checks if Ollama is running, then LM Studio, and defaults to Ollama if neither is found. Use `./run.sh lmstudio` or `./run.sh ollama` to force a backend.

Override via environment: `AETHER_LLM_BACKEND=lm_studio ./run.sh`

## Architecture

```
src/aether/
├── main.py           # Entry point — launches PyQt6 UI + system tray
├── config.py         # Pydantic settings (blocked_commands, max_tokens)
├── AGENTS.md         # Agent guidance for AI coding assistants
├── core/
│   ├── agent.py      # ReAct loop with cancel + real-time callbacks
│   ├── tools.py      # ToolSpec / ToolLibrary registry
│   └── context.py    # System context (OS, active window, clipboard)
├── llm/
│   └── client.py     # LLMClient ABC + OllamaClient + LmStudioClient + factory
├── memory/
│   └── store.py      # SQLite + ChromaDB persistent memory
├── tools/
│   ├── factory.py    # All 23 tool registrations
│   ├── screenshot.py # Screen capture, OCR, vision
│   ├── system.py     # File I/O, clipboard, shell
│   ├── mouse.py      # Mouse/keyboard automation
│   ├── browser.py    # Playwright browser automation
│   └── voice.py      # STT (faster-whisper) + TTS (piper)
└── ui/
    ├── window.py     # Chat overlay, voice button, interrupt, tray
    └── overlay.py    # Visual highlight overlay
```

## Tools

| Tool | Permission | Description |
|---|---|---|
| `screenshot` | read-only | Capture the current screen |
| `describe_screen` | read-only | Describe screen via vision AI |
| `ocr_screen` | read-only | Extract text via OCR |
| `mouse_move` | sandboxed | Move cursor to coordinates |
| `mouse_click` | sandboxed | Click at position |
| `mouse_scroll` | sandboxed | Scroll wheel |
| `keyboard_type` | sandboxed | Type text |
| `keyboard_hotkey` | sandboxed | Press key combination |
| `keyboard_press` | sandboxed | Press individual key (Enter, Tab, Escape, arrows) |
| `file_read` | sandboxed | Read files within sandbox directories |
| `file_write` | sandboxed | Write files within sandbox directories |
| `clipboard_get` | read-only | Read clipboard |
| `clipboard_set` | sandboxed | Write clipboard |
| `shell_run` | sandboxed | Execute shell commands |
| `browser_launch` | sandboxed | Open browser to URL |
| `browser_navigate` | sandboxed | Navigate browser |
| `browser_click` | sandboxed | Click element via CSS selector |
| `browser_type` | sandboxed | Type into input field |
| `browser_extract` | read-only | Extract page text |
| `browser_close` | sandboxed | Close browser |
| `speak` | read-only | Text-to-speech |
| `transcribe` | read-only | Speech-to-text |
| `record_audio` | sandboxed | Record microphone |

## Configuration

Settings are managed via environment variables with the `AETHER_` prefix or a `.env` file:

| Variable | Default | Description |
|---|---|---|
| `AETHER_LLM_BACKEND` | auto | `ollama` or `lm_studio` |
| `AETHER_OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `AETHER_LM_STUDIO_HOST` | `http://localhost:1234` | LM Studio server URL |
| `AETHER_TEXT_MODEL` | auto | Model name (auto-detected if empty) |
| `AETHER_VISION_MODEL` | `llava:7b` | Vision model for describe_screen |
| `AETHER_PERMISSION_MODE` | `sandboxed` | `read-only`, `sandboxed`, `supervised`, `autonomous` |
| `AETHER_MAX_TOKENS` | `4096` | Max tokens per LLM response |
| `AETHER_CONTEXT_WINDOW` | `8192` | Context window size (Ollama: num_ctx, LM Studio) |
| `AETHER_DATA_DIR` | `~/.aether` | Data storage directory |

## Permission Modes

| Mode | Description |
|---|---|
| **read-only** | Screenshots, clipboard, OCR only. No file/mouse/shell/browser access |
| **sandboxed** | File access limited to `~/Desktop` and `~/Documents`. Shell/browser/mouse/keyboard require approval |
| **supervised** | All tools with `requires_approval` show a dialog before executing |
| **autonomous** | Full control — no approval prompts, no sandbox restrictions |

Switch modes via the system tray menu or the mode label in the status bar.

The permission mode and sandbox restrictions are included in the agent's system prompt so the model knows what it's allowed to do. Dangerous shell commands (e.g. `rm -rf /`, `mkfs`, fork bombs) are blocked regardless of mode via `settings.blocked_commands`.

## Voice (Optional)

- **STT**: `pip install faster-whisper` for speech-to-text (model pre-loaded at startup)
- **Real-time streaming**: click 🎤 to start recording, speak, then:
  - Click ⏹ to stop and send, OR
  - Pause speaking for 2.5s and the message auto-sends
- **TTS**: `pip install piper-tts` for text-to-speech, or install `speech-dispatcher` (system package)

Tools gracefully report "not installed" when optional dependencies are missing — no crashes.

## Freaky Mode

Type `/freaky` (or `/yolo`) to toggle unrestricted mode — bypasses all approval dialogs
and permission checks. Type it again to restore restrictions.

Use `/freaky <message>` for a one-shot unrestricted command.

| Command | Effect |
|---|---|
| `/freaky` | Toggle persistent unrestricted mode ON/OFF |
| `/freaky open chrome` | Run one command without restrictions, then restore |
| `/yolo` | Same as `/freaky` |

## License

MIT
