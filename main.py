from playwright.sync_api import sync_playwright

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
        for type_item in type_list:
            span = type_item.locator(
                ".activity-title>div>span>span[ng-if]"
            ).get_attribute("class")

            if (
                span == "expired item-status ng-scope"
                or span == "upcoming item-status ng-scope"
            ):
                continue

            # 构建回帖页面url
            type_url = type_item.get_attribute("id")
            if type_url is None:
                continue
            type_url = type_url.split("-")[-1]
            base_url = course_page.url.split("/ng#")[0]
            hui_tie_page = context.new_page()
            hui_tie_page.add_init_script(
                """Object.defineProperty(navigator,'webdriver',{get: () => undefined})"""
            )

            # 跳转到回帖页面
            hui_tie_page.goto(f"{base_url}/learning-activity/full-screen#/{type_url}")

            # [TODO] 在回帖页面执行回帖操作
            hui_tie_page.wait_for_timeout(10000)
            hui_tie_page.close()

        course_page.wait_for_timeout(5000)
        course_page.close()

    input("完成")
