import re
from urllib import request
from playwright.sync_api import Page


def slider_validation(index_page: Page):
    index_page.locator("#form_button").click()
    index_page.wait_for_timeout(2000)  # 等待2秒钟，确保滑块验证加载完成
    bg_style = index_page.locator("body .geetest_bg").get_attribute("style")
    slide_style = index_page.locator("body .geetest_slice_bg").get_attribute("style")
    if bg_style is None or slide_style is None:
        return
    p = r'background-image: url\("(.*?)"\);'
    bg_url: str = re.findall(p, bg_style, re.S)[0]
    slide_url: str = re.findall(p, slide_style, re.S)[0]
    print(bg_url)
    print(slide_url)
    request.urlretrieve(bg_url, "tmp/bg.png")
    request.urlretrieve(slide_url, "tmp/slide.png")
