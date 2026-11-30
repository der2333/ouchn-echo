"""课程处理模块，包含课程、讨论和回帖的处理函数。"""

import random

from playwright.sync_api import (
    BrowserContext,
    Locator,
    Page,
)
from playwright.sync_api import (
    Error as PlaywrightError,
)

from browser_utils import (
    close_page_safely,
    init_page,
    safe_navigate,
    wait_for_page_load,
)
from config import BASE_URL, MAX_RETRY, SELECTORS
from replies import REPLIES


def _open_course_discussions(course_page: Page, course_url: str) -> bool:
    """导航到课程页面并进入考核任务讨论页，达到最大重试次数后返回 False。"""
    for attempt in range(1, MAX_RETRY + 1):
        if not safe_navigate(
            course_page,
            f"{BASE_URL}{course_url}",
            f"等待课程页面加载超时，正在刷新页面 ({attempt}/{MAX_RETRY})...",
        ):
            continue

        try:
            # 如果当前不是辅导老师，切换老师身份
            teacher_role_switch = course_page.locator(SELECTORS["teacher_class"])
            if teacher_role_switch.locator("span").inner_text().strip() != "辅导老师":
                teacher_role_switch.click()
                course_page.locator(SELECTORS["teacher_list"]).get_by_text(
                    "辅导老师"
                ).click()

            course_page.locator(SELECTORS["assessment_task"]).click()
            course_page.goto(f"{course_page.url}/type")
            wait_for_page_load(course_page)
            return True
        except PlaywrightError:
            print(f"进入课程考核任务超时，重试 ({attempt}/{MAX_RETRY})...")

    return False


def process_course(context: BrowserContext, course_url: str, teacher_name: str) -> int:
    """处理单个课程页面，返回该课程新增回帖数量。"""
    course_page = context.new_page()
    replied_count = 0

    try:
        init_page(course_page)

        if not _open_course_discussions(course_page, course_url):
            print(f"课程加载多次失败，跳过该课程: {course_url}")
            return 0

        # 获取讨论列表，必要时重试刷新
        type_list = course_page.locator(SELECTORS["discussion_items"]).all()
        for _ in range(MAX_RETRY):
            if type_list:
                break
            course_page.reload()
            wait_for_page_load(course_page)
            type_list = course_page.locator(SELECTORS["discussion_items"]).all()

        if not type_list:
            print("没有找到讨论列表，跳过该课程")
            return 0

        for type_item in type_list:
            replied_count += process_discussion(
                context, course_page, type_item, teacher_name
            )
    finally:
        close_page_safely(course_page)

    return replied_count


def _open_discussion_detail(type_page: Page, detail_url: str) -> bool:
    """打开讨论详情页并筛选需要回帖的分组，达到最大重试次数后返回 False。"""
    for attempt in range(1, MAX_RETRY + 1):
        try:
            type_page.goto(detail_url)
            type_page.reload()
            wait_for_page_load(type_page)

            # 在讨论详情页面中，筛选出需要回帖的讨论
            section_select = type_page.locator(SELECTORS["section_select"])
            section_select.click()
            type_page.locator(SELECTORS["section_option"]).click()
            section_select.click()
            return True
        except PlaywrightError:
            print(f"讨论详情页加载超时，重试 ({attempt}/{MAX_RETRY})...")
    return False


def process_discussion(
    context: BrowserContext, course_page: Page, type_item: Locator, teacher_name: str
) -> int:
    """处理单个讨论，返回该讨论新增回帖数量。"""
    # 过滤不需要回帖的讨论（仅处理“进行中”）
    if type_item.get_by_text("进行中").count() == 0:
        return 0

    raw_id = type_item.get_attribute("id")
    if not raw_id:
        return 0

    activity_id = raw_id.split("-")[-1]
    course_base_url = course_page.url.split("/ng#")[0]
    detail_url = f"{course_base_url}/learning-activity/full-screen#/{activity_id}"

    type_page = context.new_page()
    reply_page: Page | None = None
    try:
        init_page(type_page)

        if not _open_discussion_detail(type_page, detail_url):
            print("讨论详情页多次加载失败，跳过当前讨论")
            return 0

        wait_for_page_load(type_page, "short")

        # 如果没有帖子，则跳过
        forum_topics = type_page.locator(SELECTORS["forum_topic"])
        if forum_topics.count() == 0:
            return 0

        # 进入最终回帖页面
        try:
            with context.expect_page() as reply_page_info:
                forum_topics.first.click()
        except PlaywrightError:
            print("回帖页面打开超时，跳过当前讨论")
            return 0

        reply_page = reply_page_info.value
        init_page(reply_page)
        wait_for_page_load(reply_page, "long")

        return process_reply_page(reply_page, teacher_name)
    finally:
        close_page_safely(reply_page)
        close_page_safely(type_page)


def _should_reply_topic(reply_page: Page, teacher_name: str) -> bool:
    """判断当前帖子是否需要由当前辅导老师回复。"""
    if not teacher_name:
        return False
    if reply_page.get_by_text(teacher_name).count() > 0:
        return False

    first_username_span = reply_page.locator(SELECTORS["username"]).first.locator(
        "span"
    )
    if first_username_span.count() == 0:
        return False
    return first_username_span.get_attribute("class") != "top"


def process_reply_page(reply_page: Page, teacher_name: str) -> int:
    """处理回帖页面的回帖操作，返回本次新增回帖数量。"""
    replied_count = 0

    while True:
        try:
            if _should_reply_topic(reply_page, teacher_name):
                reply_page.locator(SELECTORS["reply_input"]).first.click()
                reply_body = reply_page.locator(SELECTORS["reply_body"]).first
                reply_body.click()
                reply_body.fill(random.choice(REPLIES))

                reply_page.locator(SELECTORS["submit_button"]).first.click()
                replied_count += 1
                wait_for_page_load(reply_page, "short")

            next_topic_btn = reply_page.locator(SELECTORS["next_topic"])
            next_btn_class = next_topic_btn.get_attribute("class") or ""
            if "ng-hide" in next_btn_class.split():
                break

            next_topic_btn.click()
            wait_for_page_load(reply_page)
        except PlaywrightError:
            print("回帖页面超时，跳过当前讨论")
            break

    return replied_count
