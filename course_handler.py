"""
课程处理模块，包含课程和讨论的处理函数
"""

import random
from playwright.sync_api import Page, BrowserContext, Locator

from config import BASE_URL, SELECTORS, MAX_RETRY
from browser_utils import init_page, safe_navigate, wait_for_page_load
from replies import REPLIES


def process_course(context: BrowserContext, course_url: str, teacher_name: str) -> None:
    """
    处理单个课程页面
    """
    # 新建标签页并进入课程页面
    course_page = context.new_page()
    init_page(course_page)

    # 尝试导航到课程页面
    while True:
        if safe_navigate(
            course_page,
            f"{BASE_URL}{course_url}",
            "等待课程页面加载超时，正在刷新页面...",
        ):
            # 跳转到考核任务的讨论页面
            try:
                # 如果当前不是辅导老师，切换老师身份
                if (
                    course_page.locator(SELECTORS["teacher_class"])
                    .locator("span")
                    .inner_text()
                    != "辅导老师"
                ):
                    course_page.locator(SELECTORS["teacher_class"]).click()
                    course_page.locator(".teacher-list").get_by_text("辅导老师").click()

                course_page.locator(SELECTORS["assessment_task"]).click()
                course_page.goto(f"{course_page.url}/type")
                wait_for_page_load(course_page)
                break
            except Exception as _:
                continue

    # 获取讨论列表
    type_reload_i = 0
    type_list = course_page.locator(SELECTORS["discussion_items"]).all()

    # 尝试多次加载讨论列表
    while len(type_list) == 0 and type_reload_i < MAX_RETRY:
        course_page.reload()
        type_reload_i += 1
        wait_for_page_load(course_page)
        type_list = course_page.locator(SELECTORS["discussion_items"]).all()

    # 如果没有找到讨论列表，关闭页面并返回
    if len(type_list) == 0:
        print("没有找到讨论列表，跳过该课程")
        course_page.close()
        return

    # 遍历讨论列表,并执行回帖操作
    for type_item in type_list:
        process_discussion(context, course_page, type_item, teacher_name)

    # 关闭课程页面
    course_page.close()


def process_discussion(
    context: BrowserContext, course_page: Page, type_item: Locator, teacher_name: str
) -> None:
    """
    处理单个讨论
    """
    # 过滤不需要回帖的讨论
    # span = type_item.locator(SELECTORS["discussion_status"]).get_attribute("class")
    span = type_item.get_by_text("进行中").all()
    if len(span) == 0:
        return

    # 构建讨论详情页面url
    type_url = type_item.get_attribute("id")
    if type_url is None:
        return

    type_url = type_url.split("-")[-1]
    base_url = course_page.url.split("/ng#")[0]

    # 创建讨论详情页面
    type_page = context.new_page()
    init_page(type_page)

    # 跳转到讨论详情页面
    while True:
        try:
            type_page.goto(f"{base_url}/learning-activity/full-screen#/{type_url}")
            type_page.reload()
            wait_for_page_load(type_page)

            # 在讨论详情页面中，筛选出需要回帖的讨论
            type_page.locator(SELECTORS["section_select"]).click()
            type_page.locator(SELECTORS["section_option"]).click()
            type_page.locator(SELECTORS["section_select"]).click()
            break
        except Exception as _:
            print("等待讨论详情页面超时，正在刷新页面...")

    wait_for_page_load(type_page, "short")

    # 如果没有帖子，则跳过
    if type_page.locator(SELECTORS["forum_topic"]).count() == 0:
        type_page.close()
        return

    # 进入最终回帖页面
    try:
        with context.expect_page() as reply_page_info:
            type_page.locator(SELECTORS["forum_topic"]).first.click()
    except Exception as _:
        print("等待回帖页面打开超时，跳过当前讨论")
        type_page.close()
        return

    # 处理回帖页面
    reply_page = reply_page_info.value
    init_page(reply_page)
    wait_for_page_load(reply_page, "long")

    # 执行回帖操作
    process_reply_page(reply_page, teacher_name)

    # 关闭页面
    reply_page.close()
    type_page.close()


def process_reply_page(reply_page: Page, teacher_name: str) -> None:
    """
    处理回帖页面的回帖操作
    """
    while True:
        try:
            # 判断当前老师是否有回帖，如果没有，则进行回帖
            if (
                teacher_name != ""
                and reply_page.get_by_text(teacher_name).count() == 0
                and reply_page.locator(SELECTORS["username"])
                .first.locator("span")
                .count()
                != 0
                and reply_page.locator(SELECTORS["username"])
                .first.locator("span")
                .get_attribute("class")
                != "top"
            ):
                # 执行回帖操作
                reply_page.locator(SELECTORS["reply_input"]).nth(0).click()
                reply_page.locator(SELECTORS["reply_body"]).nth(0).click()
                reply_page.locator(SELECTORS["reply_body"]).nth(0).fill(
                    random.choice(REPLIES)
                )

                # 点击发帖按钮
                reply_page.locator(SELECTORS["submit_button"]).nth(0).click()
                wait_for_page_load(reply_page, "short")

            # 如果是最后一页，则跳出循环
            if (
                reply_page.locator(SELECTORS["next_topic"]).get_attribute("class")
                == "ivu-btn ivu-btn-default ng-hide"
            ):
                break

            # 不是最后一页，则点击下一页
            reply_page.locator(SELECTORS["next_topic"]).click()
            wait_for_page_load(reply_page)
        except Exception as e:
            print(f"{str(e)}回帖页面超时，跳过当前讨论")
            break
