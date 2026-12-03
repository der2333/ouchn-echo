# ouchn-echo（国开回声）

这是一个基于 Playwright 的自动化工具，面向国家开放大学（OUCHN）在线学习平台的辅导老师，提供课程讨论区自动回帖功能。

## 项目结构

```text
ouchn-echo/
├── main.py           # 主应用入口
├── run.py            # 启动脚本（兼容 PyInstaller 打包）
├── browser_utils.py  # 本地浏览器检测、启动与页面工具函数
├── config.py         # 配置文件
├── course_handler.py # 课程和讨论处理逻辑
├── replies.py        # 回帖模板
├── pyproject.toml    # 项目与依赖配置
└── README.md         # 项目说明
```

## 功能说明

- **无需下载或打包浏览器内核**：运行时自动检测用户本地已安装的浏览器，优先使用 **Google Chrome**，未安装 Chrome 时自动回退到 **Microsoft Edge**
- **登录完自动切换无头模式**：首次运行或登录过期时打开可视化浏览器引导手动登录，登录完成后自动关闭窗口并切换为后台无头模式执行
- **持久化登录状态**：登录成功后自动保存登录态至 `~/.ouchn-echo/auth_state.json`，下次启动直接以无头模式复用；支持 `--relogin` 强制重新登录切换账号
- 自动切换到辅导老师身份
- 自动遍历所有课程
- 在每个课程进行中的讨论区里，自动为未回复的帖子回帖
- 从回复模板中随机选择回复内容

## 环境要求

- Python >= 3.14
- [uv](https://docs.astral.sh/uv/)
- 本地已安装 **Google Chrome** 或 **Microsoft Edge**（无需执行 `playwright install`）

## 使用方法

1. 安装依赖

```bash
uv sync
```

2. 运行程序

```bash
uv run python main.py
```

或使用启动脚本：

```bash
uv run python run.py
```

3. 根据提示在浏览器中登录

首次运行时会自动调用本地 Chrome（或 Edge）可视化窗口，请在登录界面完成登录后回到控制台按回车继续。登录状态会自动持久化至 `~/.ouchn-echo/auth_state.json`，随后程序会自动关闭窗口并切换为无头模式在后台完成回帖。

后续运行时会自动以无头模式复用本地登录状态，仅在登录过期时才会重新弹出登录窗口。如需切换账号或强制重新登录，可传入 `--relogin` 参数：

```bash
uv run python main.py --relogin
```

## 打包为可执行文件（macOS / Windows）

项目提供跨平台 PyInstaller 配置文件 [ouchn-echo.spec](ouchn-echo.spec)，打包时仅包含 Playwright 驱动，**不包含浏览器内核**（运行时自动调用本机 Chrome / Edge）。

> 注意：PyInstaller 不支持跨平台交叉编译，请在对应目标系统上分别执行以下命令。

1. 同步依赖

```bash
uv sync
```

2. 执行打包（macOS 与 Windows 命令相同）

```bash
uv run pyinstaller --clean ouchn-echo.spec
```

3. 打包产物位置

- **macOS**：`dist/ouchn-echo`
- **Windows**：`dist\ouchn-echo.exe`

## 注意事项

- 使用前请确保本机已安装 Google Chrome 或 Microsoft Edge，且网络连接稳定
- 程序运行过程中请勿关闭浏览器
- 本工具仅供学习和研究使用，请勿用于其他用途
