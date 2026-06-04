import sys
import asyncio
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont, QIcon

from aether.config import settings
from aether.llm.client import create_llm_client
from aether.core.agent import Agent
from aether.memory.store import MemoryStore
from aether.tools.factory import create_tool_library
from aether.tools.voice import _get_whisper
from aether.ui.window import ChatWindow
from aether.ui.overlay import HighlightOverlay

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("aether")


def _generate_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(15, 52, 96))
    painter.setPen(QColor(79, 195, 247))
    painter.drawRoundedRect(4, 4, 56, 56, 12, 12)
    painter.setPen(QColor(255, 255, 255))
    painter.setFont(QFont("monospace", 28, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "Ae")
    painter.end()
    return QIcon(pixmap)


def main():
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.data_dir + "/screenshots").mkdir(parents=True, exist_ok=True)
    Path(settings.data_dir + "/audio").mkdir(parents=True, exist_ok=True)

    llm = create_llm_client()
    tools = create_tool_library(llm)
    memory = MemoryStore()
    agent = Agent(llm, tools, memory)

    app = QApplication(sys.argv)
    app.setApplicationName("Aether")
    app.setWindowIcon(_generate_icon())

    overlay = HighlightOverlay()
    window = ChatWindow(agent, llm)
    window.show()

    async def check_llm():
        available = await llm.is_available()
        if available:
            model = getattr(llm, 'text_model', '?')
            log.info("LLM connected (%s): %s", settings.llm_backend, model)
        else:
            host = settings.lm_studio_host if settings.llm_backend == "lm_studio" else settings.ollama_host
            log.warning("LLM not available at %s", host)
        window.update_llm_status(available)

    def poll_llm():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(check_llm())
            loop.close()
        except Exception as e:
            log.error("LLM check failed: %s", e)
            window.update_llm_status(False)

    def preload_stt():
        async def _load():
            try:
                log.info("Loading STT model...")
                from aether.tools.voice import _get_whisper
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(None, _get_whisper)
                log.info("STT model loaded")
                window._voice_status.emit("STT ready")
            except Exception as e:
                log.warning("STT model preload failed: %s", e)
        try:
            loop = window._loop
            asyncio.run_coroutine_threadsafe(_load(), loop)
        except Exception:
            pass

    QTimer.singleShot(500, poll_llm)
    QTimer.singleShot(2000, preload_stt)
    log.info("Aether started with %s backend", settings.llm_backend)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
