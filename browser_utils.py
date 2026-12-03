"""浏览器工具模块，提供本地浏览器启动、登录态持久化与页面操作函数。"""

import json
import os
import sys
from contextlib import suppress
from typing import TYPE_CHECKING, Any, TypedDict
from urllib.parse import urlsplit

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
)
from playwright.sync_api import (
    Error as PlaywrightError,
)

from config import AUTH_STATE_PATH, BROWSER_CONFIG, TIMEOUT

if TYPE_CHECKING:
    from pathlib import Path


class BrowserNotFoundError(RuntimeError):
    """未检测到可用的本地浏览器（Chrome / Edge）时抛出。"""


class AuthState(TypedDict):
    """持久化登录状态数据结构。"""

    storage_state: dict[str, Any]
    session_storage: dict[str, str]
    origin: str


def _build_desktop_user_agent(browser_version: str) -> str:
    """根据浏览器主版本和系统生成桌面 User-Agent，避免暴露 HeadlessChrome。"""
    major = browser_version.split(".", maxsplit=1)[0] if browser_version else "131"
    if sys.platform == "darwin":
        os_platform = "Macintosh; Intel Mac OS X 10_15_7"
    elif sys.platform == "win32":
        os_platform = "Windows NT 10.0; Win64; x64"
    else:
        os_platform = "X11; Linux x86_64"
    return (
        f"Mozilla/5.0 ({os_platform}) AppleWebKit/537.36 "
        f"(KHTML, like Gecko) Chrome/{major}.0.0.0 Safari/537.36"
    )


def _build_session_storage_init_script(
    origin: str, session_storage: dict[str, str]
) -> str:
    """生成用于恢复 sessionStorage 的初始化注入脚本。"""
    origin_json = json.dumps(origin)
    items_json = json.dumps(session_storage, ensure_ascii=False)
    return (
        "(() => {\n"
        f"  if (window.location.origin !== {origin_json}) return;\n"
        f"  const items = {items_json};\n"
        "  for (const [key, value] of Object.entries(items)) {\n"
        "    if (window.sessionStorage.getItem(key) === null) {\n"
        "      window.sessionStorage.setItem(key, value);\n"
        "    }\n"
        "  }\n"
        "})();"
    )


def launch_local_browser(
    playwright: Playwright, *, headless: bool | None = None
) -> Browser:
    """使用 Playwright 原生 channel 启动本地浏览器（优先 Chrome，其次 Edge）。"""
    use_headless = BROWSER_CONFIG["headless"] if headless is None else headless
    mode_label = "无头模式" if use_headless else "可视化模式"

    for name, channel in BROWSER_CONFIG["channels"]:
        try:
            browser = playwright.chromium.launch(
                channel=channel,
                headless=use_headless,
                args=BROWSER_CONFIG["launch_args"],
            )
        except PlaywrightError:
            continue
        print(f"已启动本地浏览器: {name} ({browser.version}) [{mode_label}]")
        return browser

    msg = "未检测到本地 Google Chrome 或 Microsoft Edge，请先安装后重试。"
    raise BrowserNotFoundError(msg)


def create_browser_context(
    browser: Browser,
    *,
    auth_state: AuthState | None = None,
    headless: bool = True,
) -> BrowserContext:
    """创建浏览器上下文，统一注入反检测脚本并按需恢复登录状态。"""
    context_kwargs: dict[str, Any] = {}
    if headless:
        context_kwargs["viewport"] = BROWSER_CONFIG["viewport"]
        context_kwargs["user_agent"] = _build_desktop_user_agent(browser.version)
    if auth_state is not None:
        context_kwargs["storage_state"] = auth_state["storage_state"]

    context = browser.new_context(**context_kwargs)
    context.add_init_script(BROWSER_CONFIG["anti_webdriver_script"])

    if auth_state and auth_state["origin"] and auth_state["session_storage"]:
        context.add_init_script(
            _build_session_storage_init_script(
                auth_state["origin"], auth_state["session_storage"]
            )
        )

    return context


def load_auth_state(path: Path = AUTH_STATE_PATH) -> AuthState | None:
    """读取本地持久化的登录状态；文件不存在或损坏时返回 None。"""
    if not path.is_file():
        return None

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError, json.JSONDecodeError:
        return None

    if not isinstance(raw, dict):
        return None

    # 兼容新格式（含 session_storage）与标准 Playwright storage_state 格式
    if "storage_state" in raw and isinstance(raw["storage_state"], dict):
        storage_state = raw["storage_state"]
        raw_session = raw.get("session_storage")
        session_storage = (
            {str(k): str(v) for k, v in raw_session.items()}
            if isinstance(raw_session, dict)
            else {}
        )
        origin = raw.get("origin") if isinstance(raw.get("origin"), str) else ""
    elif "cookies" in raw and isinstance(raw["cookies"], list):
        storage_state = raw
        session_storage = {}
        origin = ""
    else:
        return None

    return {
        "storage_state": storage_state,
        "session_storage": session_storage,
        "origin": origin,
    }


def save_auth_state(
    context: BrowserContext,
    page: Page,
    path: Path = AUTH_STATE_PATH,
) -> AuthState:
    """提取当前上下文的 Cookie、localStorage 与 sessionStorage 并持久化到本地。"""
    storage_state = dict(context.storage_state())

    parsed = urlsplit(page.url)
    origin = (
        f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else ""
    )

    session_storage: dict[str, str] = {}
    with suppress(PlaywrightError):
        evaluated = page.evaluate("() => ({ ...window.sessionStorage })")
        if isinstance(evaluated, dict):
            session_storage = {str(k): str(v) for k, v in evaluated.items()}

    auth_state: AuthState = {
        "storage_state": storage_state,
        "session_storage": session_storage,
        "origin": origin,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(
        json.dumps(auth_state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if os.name == "posix":
        with suppress(OSError):
            tmp_path.chmod(0o600)
    tmp_path.replace(path)

    return auth_state


def clear_auth_state(path: Path = AUTH_STATE_PATH) -> None:
    """删除本地持久化的登录状态文件（若存在）。"""
    with suppress(OSError):
        path.unlink()


def safe_navigate(
    page: Page, url: str, retry_message: str = "页面加载超时，正在刷新..."
) -> bool:
    """安全导航并刷新以触发 SPA 状态加载，发生 Playwright 异常时返回 False。"""
    try:
        page.goto(url)
        page.reload()
    except PlaywrightError:
        print(retry_message)
        return False
    else:
        return True


def wait_for_page_load(page: Page, timeout_type: str = "medium") -> None:
    """等待页面加载完成。"""
    page.wait_for_timeout(TIMEOUT[timeout_type])


def close_page_safely(page: Page | None) -> None:
    """安全关闭页面，避免重复关闭或页面已销毁时报错。"""
    if page is None or page.is_closed():
        return
    with suppress(PlaywrightError):
        page.close()
