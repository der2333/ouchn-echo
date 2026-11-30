"""ouchn-echo（国开回声）主入口。"""

from contextlib import suppress

from playwright.sync_api import (
    Error as PlaywrightError,
)
from playwright.sync_api import (
    sync_playwright,
)

from browser_utils import (
    init_page,
    launch_local_browser,
    wait_for_page_load,
)
from config import BASE_URL, SELECTORS
from course_handler import process_course


def main() -> None:
    """主函数入口。"""
    with sync_playwright() as p:
        browser = launch_local_browser(p)
        context = browser.new_context()

        try:
            # 初始化首页
            index_page = context.new_page()
            init_page(index_page)
            index_page.goto(f"{BASE_URL}/user/courses#/")
            index_page.wait_for_load_state("networkidle")

            # 等待用户手动登录
            input("请在打开的浏览器中完成登录，登录成功后回到此处按回车继续...")
            index_page.wait_for_load_state("networkidle")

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

            print(f"全部课程处理完成，本次共自动回帖 {total_replies} 条。")
            input("按回车键关闭浏览器并退出...")
        finally:
            with suppress(PlaywrightError):
                context.close()
            with suppress(PlaywrightError):
                browser.close()


if __name__ == "__main__":
    main()
