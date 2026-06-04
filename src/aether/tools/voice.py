import asyncio
import subprocess
import tempfile
from pathlib import Path
from functools import lru_cache
from aether.config import settings


_whisper_model = None


def _get_whisper():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        _whisper_model = WhisperModel(settings.stt_model, device="cpu", compute_type="int8")
    return _whisper_model


async def transcribe(file_path: str) -> str:
    loop = asyncio.get_running_loop()
    try:
        model = await loop.run_in_executor(None, _get_whisper)
        segments, _ = await loop.run_in_executor(
            None, lambda: model.transcribe(
                file_path,
                language="en",
                beam_size=1,
                best_of=1,
                condition_on_previous_text=False,
                without_timestamps=True,
            )
        )
        texts = [seg.text.strip() for seg in segments]
        return " ".join(t for t in texts if t)
    except ImportError:
        return "faster-whisper not installed. Run: pip install faster-whisper"
    except Exception as e:
        return f"STT failed: {e}"


async def record_audio(duration: int = 5, output_path: str | None = None) -> str:
    if output_path is None:
        output_path = str(Path(settings.data_dir) / "audio" / "input.wav")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    for cmd in [
        ["arecord", "-D", "pulse", "-d", str(duration), "-f", "S16_LE", "-r", "16000", output_path],
        ["arecord", "-d", str(duration), "-f", "S16_LE", "-r", "16000", output_path],
        ["parec", "--rate=16000", "--format=s16le", "--channels=1", "--file-format=wav", output_path],
    ]:
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
            )
            if "parec" in cmd[0]:
                await asyncio.sleep(duration)
                proc.terminate()
            else:
                await asyncio.wait_for(proc.wait(), timeout=duration + 10)
            size = Path(output_path).stat().st_size
            if size > 1000:
                return output_path
        except Exception:
            continue
    return "Recording failed: no working audio capture method"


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
