import random
from playwright.sync_api import sync_playwright

# 回帖模板
REPLIES = [
    "感谢你提出这个问题，它不仅帮助了你，也让其他同学有机会更深入地思考这个话题。",
    "你的想法很有见地，让我们一起探讨这个问题更深层次的内容。",
    "这是一个很好的问题，它触及了本章节的核心内容。",
    "谢谢你的分享，你的观点给大家提供了新的思考角度。",
    "非常赞同你的看法，同时也建议从多个维度来分析这个问题。",
    "你提出的问题很有价值，这也是很多同学共同关注的焦点。",
    "感谢你的发言，这确实是一个值得深入探讨的话题。",
    "你的思考很全面，也请其他同学积极参与讨论。",
    "这个问题很有意思，也希望你能继续保持这种求知欲。",
    "你的问题引发了很好的讨论，这正是我们学习过程中所需要的。",
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()

    index_page = context.new_page()
    index_page.add_init_script(
        """Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"""
    )

    index_page.goto("https://lms.ouchn.cn/user/courses#/")

    # [DEBUG] 自动输入我的账号密码
    index_page.locator("#loginName").fill("79295025@qq.com")
    index_page.locator("#password").fill("he6656852")
    index_page.locator("#agreeCheckBox").click()
    index_page.locator("#form_button").click()

    input("请在浏览器登录,登录完成后按回车,等待中...")

    # 切换成辅导老师
    index_page.locator("#course-role-select_ms").click()
    index_page.locator("#ui-multiselect-3-course-role-select-option-2").click()
    index_page.wait_for_timeout(5000)

    # 选择100页
    index_page.locator(".select2-choice").click()
    index_page.locator(".select2-results-dept-0").last.click()
    index_page.wait_for_timeout(5000)

    # 获取课程列表
    course_list = index_page.locator("a.ng-binding.ng-scope").all()
    index_url = "https://lms.ouchn.cn"

    # 遍历课程列表，并执行回帖操作
    for course in course_list:
        course_url = course.get_attribute("href")
        if course_url is None:
            continue

        # 新建标签页并进入课程页面
        course_page = context.new_page()
        course_page.add_init_script(
            """Object.defineProperty(navigator,'webdriver',{get: () => undefined})"""
        )
        course_page.goto(f"{index_url}{course_url}")

        # 跳转到考核任务的讨论页面
        course_page.locator('[data-label="考核任务"] a').click()
        course_page.goto(f"{course_page.url}/type")
        course_page.wait_for_timeout(7000)

        # 获取讨论列表
        type_list = course_page.locator(".learning-activity.ng-scope").all()

        # 遍历讨论列表,并执行回帖操作
        for type_item in type_list:
            # 过滤不需要回帖的讨论
            span = type_item.locator(
                ".activity-title>div>span>span[ng-if]"
            ).get_attribute("class")

            if (
                span == "expired item-status ng-scope"
                or span == "upcoming item-status ng-scope"
            ):
                continue

            # 构建讨论详情页面url
            type_url = type_item.get_attribute("id")
            if type_url is None:
                continue
            type_url = type_url.split("-")[-1]
            base_url = course_page.url.split("/ng#")[0]
            type_page = context.new_page()
            type_page.add_init_script(
                """Object.defineProperty(navigator,'webdriver',{get: () => undefined})"""
            )

            # 跳转到讨论详情页面
            type_page.goto(f"{base_url}/learning-activity/full-screen#/{type_url}")
            type_page.wait_for_timeout(10000)

            # 在讨论详情页面中，筛选出需要回帖的讨论
            type_page.locator("#section-select_ms").click()
            type_page.locator("#ui-multiselect-2-section-select-option-0").click()
            type_page.wait_for_timeout(5000)

            # 进入最终回帖页面
            if type_page.locator(".forum-topic-item.ng-scope").count() == 0:
                type_page.close()
                continue
            with context.expect_page() as huitie_page_info:
                type_page.locator(".forum-topic-item.ng-scope").nth(0).click()

            huitie_page = huitie_page_info.value
            huitie_page.add_init_script(
                """Object.defineProperty(navigator,'webdriver',{get: () => undefined})"""
            )
            huitie_page.wait_for_timeout(7000)

            # [TODO] 在回帖页面完成回帖
            while True:
                huitie_page.locator(".ivu-input.ivu-input-default").nth(0).click()
                huitie_page.locator(".simditor-body.needsclick").nth(0).click()
                huitie_page.locator(".simditor-body.needsclick").nth(0).fill(
                    random.choice(REPLIES)
                )

                # 点击发帖按钮
                huitie_page.locator(".w-88.ivu-btn.ivu-btn-primary").nth(0).click()
                huitie_page.wait_for_timeout(5000)

                # 如果是最后一页，则跳出循环
                if (
                    huitie_page.locator('[ng-click="goToNextTopic()"]').get_attribute(
                        "class"
                    )
                    == "ivu-btn ivu-btn-default ng-hide"
                ):
                    break

                # 不是最后一页，则点击下一页
                huitie_page.locator('[ng-click="goToNextTopic()"]').click()
                huitie_page.wait_for_timeout(5000)

            huitie_page.close()

            type_page.wait_for_timeout(5000)
            type_page.close()

        course_page.wait_for_timeout(5000)
        course_page.close()

    input("完成")
