import subprocess
from aether.config import settings


async def mouse_move(x: int, y: int) -> str:
    if settings.permission_mode == "read-only":
        return "Mouse control disabled in read-only mode"
    try:
        subprocess.run(
            ["ydotool", "mousemove", "--x", str(x), "--y", str(y)],
            capture_output=True, timeout=5
        )
        return f"Moved mouse to ({x}, {y})"
    except Exception:
        try:
            import pyautogui
            pyautogui.moveTo(x, y)
            return f"Moved mouse to ({x}, {y})"
        except Exception as e:
            return f"Mouse move failed: {e}"


async def mouse_click(button: str = "left", x: int | None = None, y: int | None = None) -> str:
    if settings.permission_mode == "read-only":
        return "Mouse click disabled in read-only mode"
    try:
        b = 0 if button == "left" else 2 if button == "right" else 1
        if x is not None and y is not None:
            subprocess.run(
                ["ydotool", "mousemove", "--x", str(x), "--y", str(y)],
                capture_output=True, timeout=3
            )
        subprocess.run(["ydotool", "click", str(b)], capture_output=True, timeout=3)
        return f"Clicked {button} button"
    except Exception as e:
        return f"Click failed: {e}"


async def mouse_scroll(clicks: int) -> str:
    if settings.permission_mode == "read-only":
        return "Scroll disabled in read-only mode"
    try:
        direction = "up" if clicks > 0 else "down"
        subprocess.run(
            ["ydotool", "scroll", "--y", str(clicks * 15)],
            capture_output=True, timeout=3
        )
        return f"Scrolled {direction} {abs(clicks)} clicks"
    except Exception as e:
        return f"Scroll failed: {e}"


async def keyboard_type(text: str) -> str:
    if settings.permission_mode == "read-only":
        return "Keyboard input disabled in read-only mode"
    try:
        subprocess.run(["wtype", text], capture_output=True, timeout=10)
        return f"Typed {len(text)} characters"
    except Exception:
        try:
            import pyautogui
            pyautogui.write(text, interval=0.01)
            return f"Typed {len(text)} characters"
        except Exception as e:
            return f"Keyboard type failed: {e}"


async def keyboard_press(key: str) -> str:
    if settings.permission_mode == "read-only":
        return "Keyboard input disabled in read-only mode"
    try:
        subprocess.run(["ydotool", "key", key], capture_output=True, timeout=5)
        return f"Pressed key: {key}"
    except Exception:
        try:
            import pyautogui
            pyautogui.press(key)
            return f"Pressed key: {key}"
        except Exception as e:
            return f"Keyboard press failed: {e}"


async def keyboard_hotkey(keys: list[str]) -> str:
    if settings.permission_mode == "read-only":
        return "Hotkey disabled in read-only mode"
    try:
        import pyautogui
        pyautogui.hotkey(*keys)
        return f"Pressed {'+'.join(keys)}"
    except Exception as e:
        return f"Hotkey failed: {e}"
