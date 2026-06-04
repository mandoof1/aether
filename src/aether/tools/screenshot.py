import subprocess
from pathlib import Path
from PIL import Image
from aether.config import settings
from aether.llm.client import LLMClient, create_llm_client


async def capture_screenshot(path: str | None = None) -> str:
    if path is None:
        path = str(Path(settings.data_dir) / "screenshots" / "latest.png")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["import", "-window", "root", path],
            capture_output=True, text=True, timeout=10
        )
        if Path(path).exists():
            return path
    except Exception:
        pass
    try:
        import mss
        with mss.mss() as sct:
            sct.shot(output=path)
        if Path(path).exists():
            return path
    except Exception:
        pass
    return "Screenshot failed: neither ImageMagick 'import' nor mss library is available. Install ImageMagick: sudo apt install imagemagick, or mss: pip install mss"


async def describe_screenshot(llm: "LLMClient", path: str) -> str:
    desc = await llm.vision(
        [{"role": "user", "content": "Describe what you see on this screen in detail. List all visible UI elements, windows, and their approximate locations."}],
        path,
    )
    return desc


async def ocr_screenshot(path: str) -> str:
    try:
        import pytesseract
        text = pytesseract.image_to_string(Image.open(path))
        return text if text.strip() else "No text found on screen."
    except Exception as e:
        return f"OCR failed: {e}"
