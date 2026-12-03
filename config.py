"""配置文件，包含网站 URL、超时时间、浏览器选项和页面定位器。"""

from pathlib import Path
from typing import TypedDict


class ViewportSize(TypedDict):
    """浏览器视口尺寸类型定义。"""

    width: int
    height: int


class BrowserConfig(TypedDict):
    """浏览器启动配置类型定义。"""

    headless: bool
    viewport: ViewportSize
    channels: tuple[tuple[str, str], ...]
    launch_args: list[str]
    anti_webdriver_script: str


# 网站基础 URL
BASE_URL = "https://lms.ouchn.cn"
COURSES_URL = f"{BASE_URL}/user/courses#/"

# 本地持久化登录状态路径
AUTH_STATE_PATH = Path.home() / ".ouchn-echo" / "auth_state.json"

# 页面超时和等待时间（毫秒）
TIMEOUT: dict[str, int] = {
    "short": 5000,
    "medium": 7000,
    "long": 10000,
}

# 浏览器配置（通过 Playwright 原生 channel 启动本地浏览器，优先 Chrome，其次 Edge）
BROWSER_CONFIG: BrowserConfig = {
    "headless": True,
    "viewport": {
        "width": 1440,
        "height": 900,
    },
    "channels": (
        ("Google Chrome", "chrome"),
        ("Microsoft Edge", "msedge"),
    ),
    "launch_args": [
        "--disable-blink-features=AutomationControlled",
    ],
    "anti_webdriver_script": (
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    ),
}

# 页面定位器
SELECTORS: dict[str, str] = {
    "teacher_role": "#ui-multiselect-3-course-role-select-option-2",
    "role_select": "#course-role-select_ms",
    "page_size": ".select2-choice",
    "last_page_option": ".select2-results-dept-0",
    "teacher_name": "#userCurrentName",
    "course_list": "a.ng-binding.ng-scope",
    "assessment_task": '[data-label="考核任务"] a',
    "discussion_items": ".learning-activity.ng-scope",
    "discussion_status": ".activity-title>div>span>span[ng-if]",
    "section_select": "#section-select_ms",
    "section_option": "#ui-multiselect-2-section-select-option-0",
    "forum_topic": ".forum-topic-item.ng-scope",
    "username": ".forum-topic-detail .username",
    "reply_input": ".ivu-input.ivu-input-default",
    "reply_body": ".simditor-body.needsclick",
    "submit_button": ".w-88.ivu-btn.ivu-btn-primary",
    "next_topic": '[ng-click="goToNextTopic()"]',
    "teacher_class": ".change-teacher",
    "teacher_list": ".teacher-list",
}

# 重试配置
MAX_RETRY = 4
