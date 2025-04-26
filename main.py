from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)

    page = browser.new_page()
    page.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        })
    """)

    page.goto("https://lms.ouchn.cn/user/courses#/")

    input("请登录")
    page.wait_for_timeout(5000)

    page.locator(".ng-binding ng-scope").click()
    input("完成")
