from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    llm_backend: str = "ollama"
    ollama_host: str = "http://localhost:11434"
    lm_studio_host: str = "http://localhost:1234"
    text_model: str = ""
    vision_model: str = "llava:7b"
    stt_model: str = "base"
    tts_model: str = "piper"
    permission_mode: str = "sandboxed"
    sandbox_dirs: list[str] = [str(Path.home() / "Desktop"), str(Path.home() / "Documents")]
    max_tool_calls: int = 25
    context_window: int = 8192
    screenshot_interval: int = 5
    data_dir: str = str(Path.home() / ".aether")
    hotkey: str = "ctrl+shift+space"
    theme: str = "dark"

    model_config = {"env_prefix": "AETHER_", "env_file": ".env"}


settings = Settings()
