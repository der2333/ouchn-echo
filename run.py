"""
国开自动回帖工具启动脚本
"""

import os
import sys
import subprocess

if __name__ == "__main__":
    # 确保在正确的工作目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    # 运行主应用
    try:
        print("正在启动自动回帖工具...")
        subprocess.run([sys.executable, "main.py"], check=True)
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {str(e)}")
    finally:
        input("按任意键退出...")
