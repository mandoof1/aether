from playwright.async_api import async_playwright


_browser = None
_page = None


async def browser_launch(url: str = "https://www.google.com") -> str:
    global _browser, _page
    try:
        p = await async_playwright().start()
        _browser = await p.chromium.launch(headless=False)
        _page = await _browser.new_page()
        await _page.goto(url, wait_until="domcontentloaded", timeout=30000)
        return f"Browser opened to {url}"
    except Exception as e:
        return f"Browser launch failed: {e}"


async def browser_navigate(url: str) -> str:
    global _page
    if _page is None:
        return "No browser open. Launch one first."
    try:
        await _page.goto(url, wait_until="domcontentloaded", timeout=30000)
        return f"Navigated to {url}"
    except Exception as e:
        return f"Navigation failed: {e}"


async def browser_click(selector: str) -> str:
    global _page
    if _page is None:
        return "No browser open."
    try:
        await _page.click(selector, timeout=10000)
        return f"Clicked {selector}"
    except Exception as e:
        return f"Click failed: {e}"


async def browser_type(selector: str, text: str) -> str:
    global _page
    if _page is None:
        return "No browser open."
    try:
        await _page.fill(selector, text)
        return f"Typed into {selector}"
    except Exception as e:
        return f"Type failed: {e}"


async def browser_extract(selector: str | None = None) -> str:
    global _page
    if _page is None:
        return "No browser open."
    try:
        if selector:
            els = await _page.query_selector_all(selector)
            texts = [await el.inner_text() for el in els[:20]]
            return "\n".join(texts) if texts else "No elements found"
        text = await _page.evaluate("document.body.innerText")
        return text[:5000]
    except Exception as e:
        return f"Extract failed: {e}"


async def browser_close() -> str:
    global _browser, _page
    if _browser:
        await _browser.close()
        _browser = None
        _page = None
    return "Browser closed"
