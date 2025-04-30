import random
from playwright.sync_api import sync_playwright

from replies import REPLIES


with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()

    index_page = context.new_page()
    index_page.add_init_script(
        """Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"""
    )

    index_page.goto("https://lms.ouchn.cn/user/courses#/")

    input("请在浏览器登录，登录完成后按回车，等待中...")

    # 切换成辅导老师
    index_page.locator("#course-role-select_ms").click()
    index_page.locator("#ui-multiselect-3-course-role-select-option-2").click()
    index_page.wait_for_timeout(5000)

    # 选择100页
    index_page.locator(".select2-choice").click()
    index_page.locator(".select2-results-dept-0").last.click()
    index_page.wait_for_timeout(5000)

    # 获取当前页面的老师名字
    teacher_name = index_page.locator("#userCurrentName").text_content()
    print(f"当前老师: {teacher_name}")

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
        while True:
            try:
                course_page.goto(f"{index_url}{course_url}")
                course_page.reload()

                # 跳转到考核任务的讨论页面
                course_page.locator('[data-label="考核任务"] a').click()
                course_page.goto(f"{course_page.url}/type")
                course_page.wait_for_timeout(7000)
                break
            except Exception as _:
                print("等待课程页面加载超时，正在刷新页面...")

        # 获取讨论列表
        type_reload_i = 0
        type_list = course_page.locator(".learning-activity.ng-scope").all()
        while len(type_list) == 0 and type_reload_i < 4:
            course_page.reload()
            type_reload_i += 1
            course_page.wait_for_timeout(7000)  # 等待页面加载
            type_list = course_page.locator(".learning-activity.ng-scope").all()
        if len(type_list) == 0:
            print("没有找到讨论列表，跳过该课程")
            course_page.close()
            continue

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
            while True:
                try:
                    type_page.goto(
                        f"{base_url}/learning-activity/full-screen#/{type_url}"
                    )
                    type_page.reload()
                    type_page.wait_for_timeout(7000)

                    # 在讨论详情页面中，筛选出需要回帖的讨论
                    type_page.locator("#section-select_ms").click()
                    type_page.locator(
                        "#ui-multiselect-2-section-select-option-0"
                    ).click()
                    type_page.locator("#section-select_ms").click()
                    break
                except Exception as _:
                    print("等待讨论详情页面超时，正在刷新页面...")

            type_page.wait_for_timeout(5000)

            # 如果没有帖子，则跳过
            if type_page.locator(".forum-topic-item.ng-scope").count() == 0:
                type_page.close()
                continue

            # 进入最终回帖页面
            try:
                with context.expect_page() as huitie_page_info:
                    type_page.locator(".forum-topic-item.ng-scope").first.click()
            except Exception as _:
                print("等待回帖页面打开超时，跳过当前讨论")
                type_page.close()
                continue

            huitie_page = huitie_page_info.value
            huitie_page.add_init_script(
                """Object.defineProperty(navigator,'webdriver',{get: () => undefined})"""
            )
            huitie_page.wait_for_timeout(10000)

            # [TODO] 在回帖页面完成回帖
            while True:
                try:
                    # 判断当前老师是否有回帖，如果没有，则进行回帖
                    if (
                        teacher_name is not None
                        and huitie_page.get_by_text(teacher_name).count() == 0
                        and huitie_page.locator(".forum-topic-detail .username")
                        .first.locator("span")
                        .count()
                        != 0
                        and huitie_page.locator(".forum-topic-detail .username")
                        .first.locator("span")
                        .get_attribute("class")
                        != "top"
                    ):
                        huitie_page.locator(".ivu-input.ivu-input-default").nth(
                            0
                        ).click()
                        huitie_page.locator(".simditor-body.needsclick").nth(0).click()
                        huitie_page.locator(".simditor-body.needsclick").nth(0).fill(
                            random.choice(REPLIES)
                        )

                        # 点击发帖按钮
                        huitie_page.locator(".w-88.ivu-btn.ivu-btn-primary").nth(
                            0
                        ).click()
                        huitie_page.wait_for_timeout(5000)

                    # 如果是最后一页，则跳出循环
                    if (
                        huitie_page.locator(
                            '[ng-click="goToNextTopic()"]'
                        ).get_attribute("class")
                        == "ivu-btn ivu-btn-default ng-hide"
                    ):
                        break

                    # 不是最后一页，则点击下一页
                    huitie_page.locator('[ng-click="goToNextTopic()"]').click()
                    huitie_page.wait_for_timeout(7000)
                except Exception as e:
                    print(f"{str(e)}回帖页面超时，跳过当前讨论")
                    break

            # 结束回帖，关闭页面
            huitie_page.close()
            type_page.close()

        course_page.close()

    input("完成")
