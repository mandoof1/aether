import asyncio
import subprocess
import tempfile
from pathlib import Path
from aether.config import settings


async def transcribe(file_path: str) -> str:
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(settings.stt_model, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(file_path, language="en")
        return " ".join(seg.text for seg in segments)
    except ImportError:
        return "faster-whisper not installed. Run: pip install faster-whisper"
    except Exception as e:
        return f"STT failed: {e}"


async def record_audio(duration: int = 5, output_path: str | None = None) -> str:
    if output_path is None:
        output_path = str(Path(settings.data_dir) / "audio" / "input.wav")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["arecord", "-d", str(duration), "-f", "S16_LE", "-r", "16000", output_path],
            capture_output=True, timeout=duration + 5,
        )
        return output_path
    except Exception as e:
        return f"Recording failed: {e}"


async def speak(text: str) -> str:
    try:
        import piper_tts
        out_path = str(Path(settings.data_dir) / "audio" / "output.wav")
        piper_tts.synthesize(text, out_path)
        subprocess.Popen(["paplay", out_path])
        return f"Speaking: {text[:50]}..."
    except ImportError:
        try:
            subprocess.Popen(["spd-say", text])
            return f"Speaking via speech-dispatcher: {text[:50]}..."
        except Exception:
            pass
        return "TTS not available. Install piper-tts or speech-dispatcher"
    except Exception as e:
        return f"TTS failed: {e}"
