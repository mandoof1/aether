# Aether — Agent Guidance

## Project overview
A privacy-focused local-first AI desktop agent with full PC control. Runs entirely offline via Ollama or LM Studio. Python 3.11+ with PyQt6 UI.

## Key files
- `src/aether/core/agent.py` — ReAct loop: goal → tool → observe → loop/finish. Keeps `self.messages` across `run()` calls for conversation continuity.
- `src/aether/llm/client.py` — `LLMClient` ABC + `OllamaClient` + `LmStudioClient` + `create_llm_client()` factory. Auto-detects models via `/api/tags` (Ollama) or `/v1/models` (LM Studio).
- `src/aether/config.py` — Pydantic settings; `text_model=""` triggers auto-detect. Controlled via `AETHER_*` env vars or `.env`.
- `src/aether/ui/window.py` — PyQt6 chat window with persistent async event loop (single daemon thread), approval dialogs, interrupt (Esc/button), real-time thinking display.
- `src/aether/tools/factory.py` — Registers all 23 tools; `create_tool_library(llm)` receives the LLM client for vision-dependent tools.
- `src/aether/tools/screenshot.py` — `describe_screenshot(llm, path)` reuses the existing LLM client instead of creating a new one.
- `src/aether/tools/system.py` — `shell_run` checks `settings.blocked_commands` before executing. File tools respect `settings.sandbox_dirs`.
- `src/aether/memory/store.py` — SQLite + ChromaDB; `search()` is called from agent to inject relevant memories into system prompt.

## What the agent does well
- Adding new tools (register in `factory.py`, implement handler in correct `tools/*.py`)
- Wiring UI signals (chat window ↔ agent callbacks via `pyqtSignal`)
- Fixing backend-specific LLM quirks (argument format conversion, reasoning_content passthrough, auto model detection)
- Adding config fields in `config.py` (supports env vars with `AETHER_*` prefix)
- Permission enforcement (tiers: read-only → sandboxed → supervised → autonomous, checked in tool handlers)

## Backend-specific notes
- **LM Studio**: OpenAI-compatible API at `/v1/chat/completions`. Arguments must be JSON strings in tool_calls. `max_tokens` sent in body. Model auto-detected via `/v1/models`.
- **Ollama**: Native API at `/api/chat`. `num_ctx` set via `options`. Vision models filtered out during auto-detect (families with "clip"). Tool call IDs auto-generated.
- Test both backends when making LLM-related changes.

## Testing
```bash
./run.sh          # auto-detect backend
python -m aether  # or run directly
```

When adding new dependencies, install in the venv:
```bash
source .venv/bin/activate
pip install <package>
```
