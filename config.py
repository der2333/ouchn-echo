"""
配置文件，包含网站URL和超时时间等配置项
"""

# 用户账号密码
USERNAME = "79295025@qq.com"  # 替换为你的
PASSWORD = "he6656852"  # 替换为你的密码

# 网站基础URL
BASE_URL = "https://lms.ouchn.cn"

# 页面超时和等待时间（毫秒）
TIMEOUT = {
    "short": 5000,
    "medium": 7000,
    "long": 10000,
}

# 浏览器配置
BROWSER_CONFIG = {
    "headless": False,
    "anti_webdriver_script": """Object.defineProperty(navigator, 'webdriver', {get: () => undefined})""",
}

# 页面定位器
SELECTORS = {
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
}

# 重试配置
MAX_RETRY = 4
