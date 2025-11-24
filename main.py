"""
国开自动回帖工具主入口
"""

from playwright.sync_api import sync_playwright

from config import BASE_URL, SELECTORS
from browser_utils import init_page, wait_for_page_load
from course_handler import process_course


def main():
    """
    主函数入口
    """
    with sync_playwright() as p:
        # 初始化浏览器
        browser = p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36",
            ],
        )
        context = browser.new_context()

        # 初始化首页
        index_page = context.new_page()
        init_page(index_page)
        index_page.goto(f"{BASE_URL}/user/courses#/")
        index_page.wait_for_load_state("networkidle")

        # 填写用户信息用户
        input("等待输入用户名、密码")

        index_page.wait_for_load_state("networkidle")

        # 切换成辅导老师
        index_page.locator(SELECTORS["role_select"]).click()
        index_page.locator(SELECTORS["teacher_role"]).click()
        wait_for_page_load(index_page, "short")

        # 选择100页
        try:
            index_page.locator(SELECTORS["page_size"]).click()
            index_page.locator(SELECTORS["last_page_option"]).last.click()
            wait_for_page_load(index_page, "short")
        except Exception as _:
            pass

        # 获取当前页面的老师名字
        teacher_name = (
            index_page.locator(SELECTORS["teacher_name"]).text_content() or ""
        )
        if teacher_name:
            print(f"当前老师: {teacher_name}")
        else:
            print("警告: 未能获取到老师名字")

        # 获取课程列表
        course_list = index_page.locator(SELECTORS["course_list"]).all()

        # 遍历课程列表，并执行回帖操作
        for course in course_list:
            course_url = course.get_attribute("href")
            if course_url is None:
                continue

            # 处理单个课程
            process_course(context, course_url, teacher_name)

        # 完成提示
        print("完成")


if __name__ == "__main__":
    main()
