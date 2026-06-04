import asyncio
import concurrent.futures
import threading
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QSystemTrayIcon, QMenu,
    QDialog, QDialogButtonBox,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor, QKeyEvent

from aether.config import settings
from aether.llm.client import LLMClient
from aether.core.agent import Agent
from aether.tools.voice import record_audio, transcribe


class ApprovalDialog(QDialog):
    def __init__(self, tool_name: str, args: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Aether — Action Approval")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.resize(450, 200)
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"<b>Tool: {tool_name}</b>"))
        args_text = "\n".join(f"  {k}: {v}" for k, v in args.items())
        layout.addWidget(QLabel(f"Arguments:<br><pre>{args_text}</pre>"))
        layout.addWidget(QLabel(f"Mode: <b>{settings.permission_mode}</b>"))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.setLayout(layout)


class ChatWindow(QMainWindow):
    _agent_done = pyqtSignal(str)
    _agent_error = pyqtSignal(str)
    _agent_thought = pyqtSignal(str)
    _agent_reasoning = pyqtSignal(str)
    _agent_tool_call = pyqtSignal(str, object)
    _approval_requested = pyqtSignal(object, str, object)
    _voice_status = pyqtSignal(str)
    _voice_partial = pyqtSignal(str)
    _voice_completed = pyqtSignal(str)

    def __init__(self, agent: Agent, llm: LLMClient):
        super().__init__()
        self.agent = agent
        self.llm = llm
        self.setWindowTitle("Aether")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.resize(600, 550)

        self._agent_running = False
        self._recording = False
        self._partial_texts: list[str] = []
        self._freaky_mode = False
        self._saved_mode = ""

        self._silence_timer = QTimer()
        self._silence_timer.setSingleShot(True)
        self._silence_timer.timeout.connect(self._on_silence_timeout)

        self._agent_done.connect(self._on_response)
        self._agent_error.connect(self._on_error)
        self._agent_thought.connect(self._show_thought)
        self._agent_reasoning.connect(self._show_reasoning)
        self._agent_tool_call.connect(self._show_tool_call)
        self._approval_requested.connect(self._handle_approval)
        self._voice_status.connect(self._on_voice_status)
        self._voice_partial.connect(self._on_voice_partial)
        self._voice_completed.connect(self._on_voice_completed)

        self._loop = asyncio.new_event_loop()
        self._loop_thread = threading.Thread(target=self._run_loop, daemon=True)
        self._loop_thread.start()

        self._build_ui()
        self._build_tray()

    def _run_loop(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _build_ui(self):
        cw = QWidget()
        self.setCentralWidget(cw)
        layout = QVBoxLayout(cw)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        header = QLabel("Aether — Local AI Desktop Agent")
        header.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px; color: #4fc3f7;")
        layout.addWidget(header)

        self.chat_area = QTextEdit()
        self.chat_area.setReadOnly(True)
        self.chat_area.setFont(QFont("monospace", 10))
        self.chat_area.setStyleSheet("""
            QTextEdit {
                background-color: #1a1a2e;
                color: #e0e0e0;
                border: 1px solid #333;
                border-radius: 6px;
                padding: 8px;
            }
        """)
        layout.addWidget(self.chat_area, 1)

        input_layout = QHBoxLayout()

        self.interrupt_btn = QPushButton("⏹")
        self.interrupt_btn.setToolTip("Interrupt (Esc)")
        self.interrupt_btn.setFixedWidth(40)
        self.interrupt_btn.setEnabled(False)
        self.interrupt_btn.setStyleSheet("""
            QPushButton {
                background-color: #5c1010;
                color: #ff5252;
                border: 1px solid #ff5252;
                border-radius: 6px;
                padding: 6px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #7a1515; }
            QPushButton:disabled { background-color: #333; color: #555; border-color: #444; }
        """)
        self.interrupt_btn.clicked.connect(self.interrupt)
        input_layout.addWidget(self.interrupt_btn)

        self.voice_btn = QPushButton("🎤")
        self.voice_btn.setToolTip("Record voice input")
        self.voice_btn.setFixedWidth(40)
        self.voice_btn.setStyleSheet("""
            QPushButton {
                background-color: #333;
                color: #e0e0e0;
                border: 1px solid #555;
                border-radius: 6px;
                padding: 6px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #444; }
        """)
        self.voice_btn.clicked.connect(self.record_voice)
        input_layout.addWidget(self.voice_btn)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type a message... (Enter to send)")
        self.input_field.setStyleSheet("""
            QLineEdit {
                background-color: #16213e;
                color: #e0e0e0;
                border: 1px solid #333;
                border-radius: 6px;
                padding: 8px;
                font-size: 13px;
            }
        """)
        self.input_field.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.input_field, 1)

        self.send_btn = QPushButton("Send")
        self.send_btn.setStyleSheet("""
            QPushButton {
                background-color: #0f3460;
                color: #e0e0e0;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #1a5276; }
            QPushButton:pressed { background-color: #0a2a4a; }
            QPushButton:disabled { background-color: #333; color: #666; }
        """)
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)

        layout.addLayout(input_layout)

        status_layout = QHBoxLayout()
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #888; font-size: 11px;")
        status_layout.addWidget(self.status_label, 1)

        self.mode_label = QLabel(f"Mode: {settings.permission_mode}")
        self.mode_label.setStyleSheet("color: #888; font-size: 11px;")
        status_layout.addWidget(self.mode_label)

        self.llm_status = QLabel("")
        self.llm_status.setStyleSheet("color: #888; font-size: 11px;")
        status_layout.addWidget(self.llm_status)

        layout.addLayout(status_layout)

        self.setStyleSheet("""
            QMainWindow { background-color: #0a0a1a; }
            QWidget { background-color: #0a0a1a; }
        """)

    def _build_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setToolTip("Aether — Desktop Agent")
        menu = QMenu()

        show_action = menu.addAction("Show/Hide")
        show_action.triggered.connect(self.toggle_visibility)

        menu.addSeparator()
        mode_menu = menu.addMenu("Permission Mode")
        for mode in ["read-only", "sandboxed", "supervised", "autonomous"]:
            ma = mode_menu.addAction(mode)
            ma.setCheckable(True)
            ma.setChecked(mode == settings.permission_mode)
            ma.triggered.connect(lambda checked, m=mode: self.set_mode(m))

        menu.addSeparator()
        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(self.quit_app)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda r: self.toggle_visibility() if r == QSystemTrayIcon.ActivationReason.DoubleClick else None
        )
        self.tray.show()

    def keyPressEvent(self, event: QKeyEvent | None):
        if event and event.key() == Qt.Key.Key_Escape and self._agent_running:
            self.interrupt()
            event.accept()
        elif event:
            super().keyPressEvent(event)

    def toggle_visibility(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.activateWindow()

    def set_mode(self, mode: str):
        settings.permission_mode = mode
        self.mode_label.setText(f"Mode: {mode}")
        self.append_chat("System", f"Permission mode changed to: {mode}", "#ffa726")

    def quit_app(self):
        self._loop.call_soon_threadsafe(self._loop.stop)
        self.tray.hide()
        QApplication.quit()

    def interrupt(self):
        if not self._agent_running:
            return
        self.agent.cancel()
        self._agent_running = False
        self.interrupt_btn.setEnabled(False)
        self.status_label.setText("Interrupted")
        self.append_chat("System", "Interrupted by user", "#ff5252")
        self.set_ui_enabled(True)

    def record_voice(self):
        if self._recording:
            self._stop_recording()
        else:
            self._start_recording()

    def _start_recording(self):
        self._recording = True
        self._partial_texts = []
        self.voice_btn.setText("⏹")
        self.voice_btn.setToolTip("Stop recording")
        self._voice_status.emit("Recording...")
        self._silence_timer.stop()
        self._record_next_chunk()

    def _record_next_chunk(self):
        if not self._recording:
            return
        idx = len(self._partial_texts)
        chunk_path = str(Path(settings.data_dir) / "audio" / f"chunk_{idx}.wav")

        async def _chunk():
            path = await record_audio(3, chunk_path)
            if path.endswith(".wav"):
                text = await transcribe(path)
                return text
            return ""

        future = asyncio.run_coroutine_threadsafe(_chunk(), self._loop)
        future.add_done_callback(self._on_chunk_done)

    def _on_chunk_done(self, f: concurrent.futures.Future):
        try:
            text = f.result()
            if text and not text.startswith("STT failed") and not text.startswith("faster-whisper"):
                self._partial_texts.append(text)
            else:
                self._partial_texts.append("")
            full = " ".join(self._partial_texts)
            self._voice_partial.emit(full)
        except Exception:
            self._voice_partial.emit(" ".join(self._partial_texts) if self._partial_texts else "")
        if self._recording:
            self._record_next_chunk()

    def _stop_recording(self):
        self._recording = False
        self._silence_timer.stop()
        full = " ".join(self._partial_texts)
        self._voice_completed.emit(full if full else "")

    def _on_silence_timeout(self):
        if not self._recording:
            return
        self._recording = False
        full = " ".join(self._partial_texts).strip()
        if full:
            self.send_message(full)
        self.voice_btn.setText("🎤")
        self.voice_btn.setToolTip("Record voice input")
        self.status_label.setText("Voice captured" if full else "No speech detected")

    def _on_voice_status(self, msg: str):
        self.status_label.setText(msg)

    def _on_voice_partial(self, text: str):
        self.input_field.setText(text)
        n = len(self._partial_texts)
        self._voice_status.emit(f"Recording... {n}s captured")
        if text.strip():
            self._silence_timer.start(2500)

    def _on_voice_completed(self, text: str):
        self.voice_btn.setText("🎤")
        self.voice_btn.setToolTip("Record voice input")
        if text:
            self.send_message(text)
        else:
            self.status_label.setText("No speech detected")

    def send_message(self, text: str = ""):
        if not text:
            text = self.input_field.text().strip()
        if not text:
            return

        saved_mode = settings.permission_mode

        freaky_oneshot = False
        for prefix in ("/freaky", "/yolo"):
            if text.lower().startswith(prefix):
                text = text[len(prefix):].strip()
                if not text:
                    self._freaky_mode = not self._freaky_mode
                    if self._freaky_mode:
                        self._saved_mode = saved_mode
                        settings.permission_mode = "autonomous"
                        self.append_chat("System", "🔞 Freaky mode ON — all restrictions bypassed", "#ff1744")
                    else:
                        settings.permission_mode = self._saved_mode if self._saved_mode else saved_mode
                        self._saved_mode = ""
                        self.append_chat("System", "Freaky mode OFF — restrictions restored", "#888")
                    return
                freaky_oneshot = True
                break

        freaky = self._freaky_mode or freaky_oneshot
        if freaky_oneshot:
            self.append_chat("System", "🔞 Freaky mode — all restrictions bypassed", "#ff1744")

        self.input_field.clear()
        self.append_chat("You", text, "#4fc3f7")
        self.set_ui_enabled(False)
        self._agent_running = True
        self.interrupt_btn.setEnabled(True)
        self.status_label.setText("Thinking...")

        def _on_thought(t: str):
            self._agent_thought.emit(t)

        def _on_reasoning(t: str):
            self._agent_reasoning.emit(t)

        def _on_tool_call(name: str, args: dict):
            self._agent_tool_call.emit(name, args)

        async def _on_approval(name: str, args: dict) -> bool:
            future = concurrent.futures.Future()
            self._approval_requested.emit(future, name, args)
            while not future.done():
                await asyncio.sleep(0.05)
            return future.result()

        if freaky:
            settings.permission_mode = "autonomous"

        async def _run():
            try:
                result = await self.agent.run(
                    text,
                    on_thought=_on_thought,
                    on_reasoning=_on_reasoning,
                    on_tool_call=_on_tool_call,
                    on_approval=None if freaky else _on_approval,
                )
                if freaky_oneshot:
                    settings.permission_mode = saved_mode
                self._agent_done.emit(result)
            except Exception as e:
                if freaky_oneshot:
                    settings.permission_mode = saved_mode
                self._agent_error.emit(str(e))

        asyncio.run_coroutine_threadsafe(_run(), self._loop)

    def _show_thought(self, text: str):
        self.chat_area.append(
            f'<div style="color: #81d4fa; font-style: italic; margin-top: 4px;">'
            f'💭 {text}</div>'
        )
        self.chat_area.moveCursor(QTextCursor.MoveOperation.End)

    def _show_reasoning(self, text: str):
        self.chat_area.append(
            f'<div style="color: #888; font-style: italic; margin-top: 4px; '
            f'border-left: 2px solid #555; padding-left: 8px;">'
            f'🤔 {text}</div>'
        )
        self.chat_area.moveCursor(QTextCursor.MoveOperation.End)

    def _show_tool_call(self, name: str, args: dict):
        args_str = ", ".join(f"{k}={v}" for k, v in args.items()) if args else ""
        self.chat_area.append(
            f'<div style="color: #ffa726; margin-top: 4px;">'
            f'🔧 <b>{name}</b>({args_str})</div>'
        )
        self.chat_area.moveCursor(QTextCursor.MoveOperation.End)

    def _handle_approval(self, future: concurrent.futures.Future, name: str, args: dict):
        dialog = ApprovalDialog(name, args, self)
        result = dialog.exec()
        future.set_result(result == QDialog.DialogCode.Accepted)

    def _on_response(self, response: str):
        self._agent_running = False
        self.interrupt_btn.setEnabled(False)
        if response == "Cancelled.":
            return
        self.append_chat("Aether", response, "#76ff03")
        self.set_ui_enabled(True)
        self.status_label.setText("Ready")

    def _on_error(self, err: str):
        self._agent_running = False
        self.interrupt_btn.setEnabled(False)
        self.append_chat("System", f"Error: {err}", "#ff5252")
        self.set_ui_enabled(True)
        self.status_label.setText("Error")

    def append_chat(self, sender: str, text: str, color: str):
        self.chat_area.append(f'<div style="color: {color}; margin-top: 8px;"><b>{sender}:</b></div>')
        self.chat_area.append(f'<div style="color: #e0e0e0; margin-left: 12px; white-space: pre-wrap;">{text}</div>')
        self.chat_area.moveCursor(QTextCursor.MoveOperation.End)

    def set_ui_enabled(self, enabled: bool):
        self.input_field.setEnabled(enabled)
        self.send_btn.setEnabled(enabled)

    def update_llm_status(self, available: bool):
        if available:
            self.llm_status.setText("🟢 LLM Connected")
            self.llm_status.setStyleSheet("color: #76ff03; font-size: 11px;")
        else:
            self.llm_status.setText("🔴 LLM Offline")
            self.llm_status.setStyleSheet("color: #ff5252; font-size: 11px;")
