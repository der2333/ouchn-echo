"""ouchn-echo（国开回声）启动脚本。"""

from playwright.sync_api import Error as PlaywrightError

from browser_utils import BrowserNotFoundError
from main import main


def run() -> None:
    """运行主程序并处理常见异常。"""
    try:
        print("正在启动 ouchn-echo（国开回声）...")
        main()
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except BrowserNotFoundError as e:
        print(f"启动失败: {e}")
    except RuntimeError as e:
        print(f"运行失败: {e}")
    except PlaywrightError as e:
        summary = str(e).splitlines()[0] if str(e) else "未知错误"
        print(f"浏览器执行出错: {summary}")
    finally:
        input("按回车键退出...")


if __name__ == "__main__":
    run()
