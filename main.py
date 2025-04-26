from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()

    index_page = context.new_page()
    index_page.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        })
    """)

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
        course_page.goto(index_url + course_url)

        # 展开课程详情
        i = course_page.locator(".expand-collapse-all-button i")
        if i.get_attribute("class") == "icon font font-toggle-all-collapsed":
            course_page.locator(".expand-collapse-all-button").click()

        # 筛选为讨论
        dropdown_list = course_page.locator(".dropdown-list.zh-CN")
        dropdown_list.evaluate('element => element.classList.remove("hide")')
        course_page.locator('[data-label="学习活动筛选-讨论"]').click()

        course_page.wait_for_timeout(30000)
        course_page.close()

    input("完成")
