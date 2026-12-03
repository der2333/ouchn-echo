"""ouchn-echo（国开回声）主入口。"""

import argparse
from contextlib import suppress

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    sync_playwright,
)
from playwright.sync_api import (
    Error as PlaywrightError,
)

from browser_utils import (
    AuthState,
    clear_auth_state,
    create_browser_context,
    launch_local_browser,
    load_auth_state,
    save_auth_state,
    wait_for_page_load,
)
from config import AUTH_STATE_PATH, BASE_URL, COURSES_URL, SELECTORS, TIMEOUT
from course_handler import process_course


def _parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="ouchn-echo（国开回声）—— 国开辅导老师讨论区自动回帖工具"
    )
    parser.add_argument(
        "--relogin",
        action="store_true",
        help="忽略本地已保存的登录状态，重新打开浏览器登录",
    )
    return parser.parse_args()


def _close_browser_safely(
    browser: Browser | None, context: BrowserContext | None
) -> None:
    """安全关闭上下文和浏览器。"""
    if context is not None:
        with suppress(PlaywrightError):
            context.close()
    if browser is not None:
        with suppress(PlaywrightError):
            browser.close()


def _is_logged_in(page: Page, *, navigate: bool = True) -> bool:
    """验证当前页面是否已处于登录后的课程列表页。"""
    if navigate:
        try:
            page.goto(COURSES_URL)
        except PlaywrightError:
            return False

    with suppress(PlaywrightError):
        page.wait_for_load_state("networkidle", timeout=TIMEOUT["long"])

    if not page.url.startswith(BASE_URL):
        return False

    try:
        page.locator(SELECTORS["role_select"]).wait_for(
            state="visible", timeout=TIMEOUT["long"]
        )
    except PlaywrightError:
        return False

    return page.url.startswith(f"{BASE_URL}/user/courses")


def _login_with_headed_browser(playwright: Playwright) -> AuthState:
    """启动可视化浏览器引导用户手动登录，并持久化保存登录状态。"""
    browser: Browser | None = None
    context: BrowserContext | None = None

    try:
        browser = launch_local_browser(playwright, headless=False)
        context = create_browser_context(browser, headless=False)
        login_page = context.new_page()
        login_page.goto(COURSES_URL)
        with suppress(PlaywrightError):
            login_page.wait_for_load_state("networkidle", timeout=TIMEOUT["long"])

        prompt = "请在打开的浏览器中完成登录，登录成功后回到此处按回车继续..."
        while True:
            input(prompt)

            if not browser.is_connected():
                msg = "登录浏览器已关闭，登录已取消。"
                raise RuntimeError(msg)

            if login_page.is_closed():
                login_page = context.new_page()

            already_on_courses = login_page.url.startswith(f"{BASE_URL}/user/courses")
            if already_on_courses and _is_logged_in(login_page, navigate=False):
                break
            if _is_logged_in(login_page, navigate=True):
                break

            prompt = "尚未检测到登录成功，请确认已在浏览器完成登录，完成后按回车重试..."

        auth_state = save_auth_state(context, login_page)
        print(f"登录成功，登录状态已保存至: {AUTH_STATE_PATH}")
        return auth_state
    finally:
        _close_browser_safely(browser, context)


def _open_authenticated_headless_session(
    playwright: Playwright, *, relogin: bool = False
) -> tuple[Browser, BrowserContext, Page]:
    """返回已登录的无头浏览器会话；若无有效本地登录态则先可视化登录再切回无头。"""
    if relogin:
        clear_auth_state()
        print("已清除本地登录状态，正在打开浏览器重新登录...")
        auth_state: AuthState | None = None
    else:
        auth_state = load_auth_state()

    if auth_state is not None:
        print("检测到本地已保存的登录状态，正在以无头模式验证...")
        browser: Browser | None = None
        context: BrowserContext | None = None
        try:
            browser = launch_local_browser(playwright, headless=True)
            context = create_browser_context(
                browser, auth_state=auth_state, headless=True
            )
            index_page = context.new_page()
            if _is_logged_in(index_page, navigate=True):
                print("本地登录状态有效，继续无头模式执行...")
                return browser, context, index_page
        except PlaywrightError:
            _close_browser_safely(browser, context)
            raise
        _close_browser_safely(browser, context)
        print("本地登录状态已失效，正在打开浏览器重新登录...")
    elif not relogin:
        print("未检测到本地登录状态，正在打开浏览器进行登录...")

    auth_state = _login_with_headed_browser(playwright)
    print("正在切换为无头模式继续执行...")

    browser = launch_local_browser(playwright, headless=True)
    context = create_browser_context(browser, auth_state=auth_state, headless=True)
    index_page = context.new_page()
    if not _is_logged_in(index_page, navigate=True):
        _close_browser_safely(browser, context)
        msg = "切换为无头模式后未能保持登录状态，请稍后重试。"
        raise RuntimeError(msg)

    return browser, context, index_page


def main() -> None:
    """主函数入口。"""
    args = _parse_args()

    with sync_playwright() as p:
        browser: Browser | None = None
        context: BrowserContext | None = None

        try:
            browser, context, index_page = _open_authenticated_headless_session(
                p, relogin=args.relogin
            )

            # 切换成辅导老师身份
            index_page.locator(SELECTORS["role_select"]).click()
            index_page.locator(SELECTORS["teacher_role"]).click()
            wait_for_page_load(index_page, "short")

            # 尝试选择最大每页展示数量（如 100 条/页）
            try:
                index_page.locator(SELECTORS["page_size"]).click()
                index_page.locator(SELECTORS["last_page_option"]).last.click()
                wait_for_page_load(index_page, "short")
            except PlaywrightError:
                print("切换每页显示数量失败，使用默认分页")

            # 获取当前页面的老师名字
            teacher_name = (
                index_page.locator(SELECTORS["teacher_name"]).text_content() or ""
            ).strip()
            if teacher_name:
                print(f"当前老师: {teacher_name}")
            else:
                print("警告: 未能获取到老师名字，将跳过自动回帖")

            # 提取所有有效的课程链接
            course_urls = [
                href
                for course in index_page.locator(SELECTORS["course_list"]).all()
                if (href := course.get_attribute("href"))
            ]
            total_courses = len(course_urls)
            print(f"共检测到 {total_courses} 门课程，开始处理...")

            total_replies = 0
            for idx, course_url in enumerate(course_urls, start=1):
                print(f"[{idx}/{total_courses}] 正在处理课程: {course_url}")
                total_replies += process_course(context, course_url, teacher_name)

            # 刷新持久化登录状态，延长有效会话生命周期
            with suppress(PlaywrightError, OSError):
                save_auth_state(context, index_page)

            print(f"全部课程处理完成，本次共自动回帖 {total_replies} 条。")
        finally:
            _close_browser_safely(browser, context)


if __name__ == "__main__":
    main()
