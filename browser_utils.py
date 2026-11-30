"""浏览器工具模块，提供本地浏览器启动和页面操作的公共函数。"""

from contextlib import suppress

from playwright.sync_api import (
    Browser,
    Page,
    Playwright,
)
from playwright.sync_api import (
    Error as PlaywrightError,
)

from config import BROWSER_CONFIG, TIMEOUT


class BrowserNotFoundError(RuntimeError):
    """未检测到可用的本地浏览器（Chrome / Edge）时抛出。"""


def launch_local_browser(playwright: Playwright) -> Browser:
    """使用 Playwright 原生 channel 启动本地浏览器（优先 Chrome，其次 Edge）。"""
    for name, channel in BROWSER_CONFIG["channels"]:
        try:
            browser = playwright.chromium.launch(
                channel=channel,
                headless=BROWSER_CONFIG["headless"],
                args=BROWSER_CONFIG["launch_args"],
            )
        except PlaywrightError:
            continue
        print(f"已启动本地浏览器: {name} ({browser.version})")
        return browser

    msg = "未检测到本地 Google Chrome 或 Microsoft Edge，请先安装后重试。"
    raise BrowserNotFoundError(msg)


def init_page(page: Page) -> None:
    """初始化页面，注入反自动化检测脚本。"""
    page.add_init_script(BROWSER_CONFIG["anti_webdriver_script"])


def safe_navigate(
    page: Page, url: str, retry_message: str = "页面加载超时，正在刷新..."
) -> bool:
    """安全导航到指定 URL 并刷新以触发 SPA 状态加载，发生 Playwright 异常时返回 False。"""
    try:
        page.goto(url)
        page.reload()
        return True
    except PlaywrightError:
        print(retry_message)
        return False


def wait_for_page_load(page: Page, timeout_type: str = "medium") -> None:
    """等待页面加载完成。"""
    page.wait_for_timeout(TIMEOUT[timeout_type])


def close_page_safely(page: Page | None) -> None:
    """安全关闭页面，避免重复关闭或页面已销毁时报错。"""
    if page is None or page.is_closed():
        return
    with suppress(PlaywrightError):
        page.close()
