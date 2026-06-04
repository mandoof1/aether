from aether.core.tools import ToolLibrary, ToolSpec
from aether.llm.client import LLMClient
from aether.tools.screenshot import capture_screenshot, describe_screenshot, ocr_screenshot
from aether.tools.system import file_read, file_write, clipboard_get, clipboard_set, shell_run
from aether.tools.mouse import mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_hotkey, keyboard_press
from aether.tools.browser import browser_launch, browser_navigate, browser_click, browser_type, browser_extract, browser_close
from aether.tools.voice import transcribe, record_audio, speak


def create_tool_library(llm: LLMClient | None = None) -> ToolLibrary:
    lib = ToolLibrary()

    lib.register(ToolSpec(
        name="screenshot",
        description="Capture the current screen",
        parameters={"type": "object", "properties": {}, "required": []},
        handler=capture_screenshot,
        permission_tier="read-only",
    ))

    async def _describe_screen():
        path = await capture_screenshot()
        if path.startswith("Screenshot failed"):
            return path
        return await describe_screenshot(llm, path)

    async def _ocr_screen():
        path = await capture_screenshot()
        if path.startswith("Screenshot failed"):
            return path
        return await ocr_screenshot(path)

    lib.register(ToolSpec(
        name="describe_screen",
        description="Get a description of what's on screen using vision AI",
        parameters={"type": "object", "properties": {}, "required": []},
        handler=_describe_screen,
        permission_tier="read-only",
    ))

    lib.register(ToolSpec(
        name="ocr_screen",
        description="Extract text from the current screen using OCR",
        parameters={"type": "object", "properties": {}, "required": []},
        handler=_ocr_screen,
        permission_tier="read-only",
    ))

    lib.register(ToolSpec(
        name="mouse_move",
        description="Move the mouse cursor to absolute coordinates",
        parameters={
            "type": "object",
            "properties": {
                "x": {"type": "integer", "description": "X coordinate"},
                "y": {"type": "integer", "description": "Y coordinate"},
            },
            "required": ["x", "y"],
        },
        handler=mouse_move,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="mouse_click",
        description="Click a mouse button at the current position or specified coordinates",
        parameters={
            "type": "object",
            "properties": {
                "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
                "x": {"type": "integer", "description": "X coordinate (optional)"},
                "y": {"type": "integer", "description": "Y coordinate (optional)"},
            },
            "required": [],
        },
        handler=mouse_click,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="mouse_scroll",
        description="Scroll the mouse wheel",
        parameters={
            "type": "object",
            "properties": {"clicks": {"type": "integer", "description": "Number of clicks (positive=up, negative=down)"}},
            "required": ["clicks"],
        },
        handler=mouse_scroll,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="keyboard_type",
        description="Type text at the current cursor position",
        parameters={
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to type"}},
            "required": ["text"],
        },
        handler=keyboard_type,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="keyboard_hotkey",
        description="Press a keyboard hotkey combination",
        parameters={
            "type": "object",
            "properties": {"keys": {"type": "array", "items": {"type": "string"}, "description": "Key names e.g. ['ctrl', 'c']"}},
            "required": ["keys"],
        },
        handler=keyboard_hotkey,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="keyboard_press",
        description="Press and release a single keyboard key (e.g. Enter, Tab, Escape, ArrowLeft, a, space)",
        parameters={
            "type": "object",
            "properties": {"key": {"type": "string", "description": "Key name to press"}},
            "required": ["key"],
        },
        handler=keyboard_press,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="file_read",
        description="Read a file from disk (sandboxed)",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Absolute path to file"}},
            "required": ["path"],
        },
        handler=file_read,
        permission_tier="sandboxed",
    ))

    lib.register(ToolSpec(
        name="file_write",
        description="Write text to a file (sandboxed)",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Absolute path to file"},
                "content": {"type": "string", "description": "Content to write"},
            },
            "required": ["path", "content"],
        },
        handler=file_write,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="clipboard_get",
        description="Get current clipboard content",
        parameters={"type": "object", "properties": {}, "required": []},
        handler=clipboard_get,
        permission_tier="read-only",
    ))

    lib.register(ToolSpec(
        name="clipboard_set",
        description="Set clipboard content",
        parameters={"type": "object", "properties": {"text": {"type": "string", "description": "Text to copy"}},
            "required": ["text"]},
        handler=clipboard_set,
        permission_tier="sandboxed",
    ))

    lib.register(ToolSpec(
        name="shell_run",
        description="Run a shell command (requires approval)",
        parameters={
            "type": "object",
            "properties": {"command": {"type": "string", "description": "Shell command to execute"}},
            "required": ["command"],
        },
        handler=shell_run,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="browser_launch",
        description="Launch a browser window",
        parameters={
            "type": "object",
            "properties": {"url": {"type": "string", "description": "URL to open"}},
            "required": [],
        },
        handler=browser_launch,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="browser_navigate",
        description="Navigate browser to a URL",
        parameters={
            "type": "object",
            "properties": {"url": {"type": "string", "description": "Full URL"}},
            "required": ["url"],
        },
        handler=browser_navigate,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="browser_click",
        description="Click an element on the browser page",
        parameters={
            "type": "object",
            "properties": {"selector": {"type": "string", "description": "CSS selector"}},
            "required": ["selector"],
        },
        handler=browser_click,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="browser_type",
        description="Type text into a browser input field",
        parameters={
            "type": "object",
            "properties": {
                "selector": {"type": "string", "description": "CSS selector"},
                "text": {"type": "string", "description": "Text to type"},
            },
            "required": ["selector", "text"],
        },
        handler=browser_type,
        requires_approval=True,
    ))

    lib.register(ToolSpec(
        name="browser_extract",
        description="Extract text from browser page or specific elements",
        parameters={
            "type": "object",
            "properties": {"selector": {"type": "string", "description": "Optional CSS selector"}},
            "required": [],
        },
        handler=browser_extract,
        permission_tier="read-only",
    ))

    lib.register(ToolSpec(
        name="browser_close",
        description="Close the browser",
        parameters={"type": "object", "properties": {}, "required": []},
        handler=browser_close,
        permission_tier="sandboxed",
    ))

    lib.register(ToolSpec(
        name="speak",
        description="Speak text aloud using TTS",
        parameters={
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to speak"}},
            "required": ["text"],
        },
        handler=speak,
        permission_tier="read-only",
    ))

    lib.register(ToolSpec(
        name="transcribe",
        description="Transcribe an audio file to text",
        parameters={
            "type": "object",
            "properties": {"file_path": {"type": "string", "description": "Path to audio file"}},
            "required": ["file_path"],
        },
        handler=transcribe,
        permission_tier="read-only",
    ))

    lib.register(ToolSpec(
        name="record_audio",
        description="Record audio from the microphone",
        parameters={
            "type": "object",
            "properties": {
                "duration": {"type": "integer", "description": "Recording duration in seconds"},
            },
            "required": [],
        },
        handler=record_audio,
        requires_approval=True,
    ))

    return lib
