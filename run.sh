#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
    "$VENV_DIR/bin/pip" install --upgrade pip
    "$VENV_DIR/bin/pip" install -r "$SCRIPT_DIR/requirements.txt"
fi

# Backend selection
# Set AETHER_LLM_BACKEND=lm_studio to use LM Studio, or ollama for Ollama (default)
if [ "$1" = "lm-studio" ] || [ "$1" = "lm_studio" ] || [ "$1" = "lmstudio" ]; then
    export AETHER_LLM_BACKEND=lm_studio
    echo "[Aether] Using LM Studio backend"
elif [ "$1" = "ollama" ]; then
    export AETHER_LLM_BACKEND=ollama
    echo "[Aether] Using Ollama backend"
elif [ -z "${AETHER_LLM_BACKEND}" ]; then
    # Auto-detect: prefer Ollama if running, else try LM Studio
    if curl -s --max-time 2 http://localhost:11434/api/tags > /dev/null 2>&1; then
        export AETHER_LLM_BACKEND=ollama
        echo "[Aether] Detected Ollama at localhost:11434"
    elif curl -s --max-time 2 http://localhost:1234/v1/models > /dev/null 2>&1; then
        export AETHER_LLM_BACKEND=lm_studio
        echo "[Aether] Detected LM Studio at localhost:1234"
    else
        export AETHER_LLM_BACKEND=ollama
        echo "[Aether] No LLM backend detected, defaulting to Ollama"
    fi
fi

PYTHONPATH="$SCRIPT_DIR/src:$PYTHONPATH" exec "$VENV_DIR/bin/python3" -m aether.main "$@"
