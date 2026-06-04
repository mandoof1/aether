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
    blocked_commands: list[str] = [
        "rm -rf /", "sudo rm -rf /", "dd if=", "mkfs.", ":(){ :|:& };:",
        "> /dev/sda", "| shutdown", "| reboot", "| poweroff",
        "chmod 777 /", "wget ", "curl ", "nc -e ",
    ]
    max_tool_calls: int = 25
    max_tokens: int = 4096
    context_window: int = 8192
    screenshot_interval: int = 5
    data_dir: str = str(Path.home() / ".aether")
    hotkey: str = "ctrl+shift+space"
    theme: str = "dark"

    model_config = {"env_prefix": "AETHER_", "env_file": ".env"}


settings = Settings()
