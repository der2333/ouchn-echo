"""
浏览器工具模块，提供浏览器初始化和页面操作的公共函数
"""

from playwright.sync_api import Page
from config import BROWSER_CONFIG, TIMEOUT


def init_page(page: Page) -> None:
    """
    初始化页面，添加反检测脚本
    """
    page.add_init_script(BROWSER_CONFIG["anti_webdriver_script"])


def safe_navigate(
    page: Page, url: str, retry_message: str = "页面加载超时，正在刷新..."
) -> bool:
    """
    安全导航到指定URL，发生异常时重试
    """
    try:
        page.goto(url)
        page.reload()
        return True
    except Exception as _:
        print(retry_message)
        return False


def wait_for_page_load(page: Page, timeout_type: str = "medium") -> None:
    """
    等待页面加载完成
    """
    page.wait_for_timeout(TIMEOUT[timeout_type])


def safe_click(page: Page, selector: str) -> bool:
    """
    安全点击元素，发生异常时返回False
    """
    try:
        page.locator(selector).click()
        return True
    except Exception as _:
        return False


def safe_fill(page: Page, selector: str, text: str) -> bool:
    """
    安全填充文本，发生异常时返回False
    """
    try:
        page.locator(selector).fill(text)
        return True
    except Exception as _:
        return False
