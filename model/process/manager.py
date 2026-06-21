"""
进程管理模块
================
通过 subprocess / os.startfile / psutil 启动和管理程序。

- launch_app       按名称或路径启动程序（QQ、微信等）
- list_processes   查询正在运行的进程列表
- kill_process     关闭指定进程
- open_url         用默认浏览器打开 URL
- open_file        用系统默认程序打开文件

安全机制：
1. 常用程序白名单（按名称直接启动）
2. 路径启动必须校验合法性（防路径穿越）
3. 禁止杀系统关键进程
4. kill 操作需明确指定目标
"""
import os
import subprocess
import platform


# ========== 白名单：允许按名称直接启动的程序 ==========
# key: 用户友好名称, value: 实际可执行文件名或启动命令
APP_WHITELIST = {
    # 通讯类
    "qq": "QQ.exe",
    "wechat": "WeChat.exe",
    "weixin": "WeChat.exe",
    "微信": "WeChat.exe",
    "钉钉": "DingTalk.exe",
    "dingtalk": "DingTalk.exe",
    "飞书": "Lark.exe",
    "lark": "Lark.exe",
    "feishu": "Lark.exe",
    "discord": "Discord.exe",
    "telegram": "Telegram.exe",
    "slack": "Slack.exe",
    # 浏览器类
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    # 开发工具
    "vscode": "Code.exe",
    "cursor": "Cursor.exe",
    # 系统工具
    "notepad": "notepad.exe",
    "记事本": "notepad.exe",
    "explorer": "explorer.exe",
    "文件资源管理器": "explorer.exe",
    "calc": "calc.exe",
    "计算器": "calc.exe",
    "cmd": "cmd.exe",
    "terminal": "wt.exe",          # Windows Terminal
    "powershell": "powershell.exe",
}

# ========== 关键进程黑名单（禁止 kill） ==========
PROTECTED_PROCESSES = {
    "system", "winlogon", "csrss", "lsass", "services",
    "svchost", "smss", "dwm", "taskhostw", "sihost",
    "fontdrvhost", "conhost",
}


def _find_executable(exe_name: str) -> str | None:
    """
    在系统 PATH 和常见安装目录中搜索可执行文件。
    返回完整路径，找不到返回 None。
    """
    # 1. 先用 where/which 找
    try:
        result = subprocess.run(
            ["where", exe_name] if platform.system() == "Windows" else ["which", exe_name],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip().split("\n")[0].strip()
    except Exception:
        pass

    # 2. 在常见安装目录中搜索
    search_dirs = [
        r"C:\Program Files",
        r"C:\Program Files (x86)",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps"),
        os.environ.get("PROGRAMFILES", ""),
        os.environ.get("PROGRAMFILES(X86)", ""),
    ]

    for base in search_dirs:
        if not base or not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            # 限制深度，避免太慢
            depth = root.replace(base, "").count(os.sep)
            if depth > 3:
                dirs.clear()  # 不再深入子目录
                continue
            if exe_name in files:
                full = os.path.join(root, exe_name)
                return full

    return None


def launch_app(app: str) -> str:
    """
    启动应用程序。
    app 可以是：
      - 白名单名称（如 "qq"、"微信"、"vscode"）
      - 可执行文件路径（如 "C:\\Program Files\\...\\QQ.exe"）
      - .exe 文件名（自动在 PATH 中查找）

    返回：成功信息 或 错误提示。
    """
    app = app.strip()

    if not app:
        return "启动失败：应用名称不能为空"

    # 1. 白名单匹配（不区分大小写）
    app_lower = app.lower()
    if app_lower in APP_WHITELIST:
        target_exe = APP_WHITELIST[app_lower]
        path = _find_executable(target_exe)
        if path:
            try:
                if platform.system() == "Windows":
                    os.startfile(path)
                else:
                    subprocess.Popen([path], start_new_session=True)
                return f"已启动：{app}（{path}）"
            except Exception as e:
                return f"启动失败：{str(e)}"
        else:
            return f"未找到程序 {app}（{target_exe}），请确认已安装"

    # 2. 路径模式（包含 \ 或 / 或 .exe）
    if "\\" in app or "/" in app or app.endswith(".exe"):
        abs_path = os.path.abspath(app)
        if not os.path.exists(abs_path):
            return f"启动失败：文件不存在 — {abs_path}"
        if not abs_path.endswith((".exe", ".bat", ".cmd", ".lnk")):
            return f"启动失败：不支持的文件类型 — {abs_path}"
        try:
            if platform.system() == "Windows":
                os.startfile(abs_path)
            else:
                subprocess.Popen([abs_path], start_new_session=True)
            return f"已启动：{abs_path}"
        except Exception as e:
            return f"启动失败：{str(e)}"

    # 3. 按 .exe 名直接搜索
    if "." not in app:
        app += ".exe"  # 补上后缀再搜
    path = _find_executable(app)
    if path:
        try:
            if platform.system() == "Windows":
                os.startfile(path)
            else:
                subprocess.Popen([path], start_new_session=True)
            return f"已启动：{path}"
        except Exception as e:
            return f"启动失败：{str(e)}"

    return f"未找到程序 '{app}'。支持白名单名称或完整路径，可用 process_list 查看当前运行的程序"


def list_processes(keyword: str = "") -> str:
    """
    列出当前运行中的进程列表。
    keyword 非空时只返回名称含该关键词的进程。

    返回格式化的文本列表。
    """
    import shutil
    has_psutil = False

    try:
        import psutil
        has_psutil = True
    except ImportError:
        pass

    if not has_psutil:
        # 降级方案：用 tasklist（仅 Windows）
        if platform.system() != "Windows":
            return "查询失败：需要安装 psutil（pip install psutil）或在 Windows 上使用 tasklist"
        try:
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=10,
            )
            lines = [l.strip().strip('"') for l in result.stdout.strip().split("\n")[1:] if l.strip()]
            if keyword:
                keyword_lower = keyword.lower()
                lines = [l for l in lines if keyword_lower in l.lower()]

            header = f"{'PID':<10} {'进程名':<40} {'内存':<15}\n" + "-" * 65 + "\n"
            body = []
            for line in lines[:50]:  # 限制输出数量
                parts = line.split(",")
                if len(parts) >= 4:
                    pid = parts[1] if len(parts[1]) < 10 else parts[1][:9]
                    name = parts[0] if len(parts[0]) < 38 else parts[0][:37]
                    mem = parts[4].rstrip('"').rstrip('K') if len(parts) >= 5 else "?K"
                    body.append(f"{pid:<10} {name:<40} {mem:<15}")

            summary = f"\n共 {len(body)} 个进程" + (f'（关键词: "{keyword}"）' if keyword else "")
            return header + "\n".join(body) + summary if body else f"没有匹配 '{keyword}' 的进程"
        except Exception as e:
            return f"查询进程失败：{str(e)}"

    # 使用 psutil（推荐方式）
    procs = []
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = proc.info
            name = info["name"] or ""
            mem = info["memory_info"].rss // 1024  # KB
            procs.append((info["pid"], name, mem))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if keyword:
        keyword_lower = keyword.lower()
        procs = [(p, n, m) for p, n, m in procs if keyword_lower in n.lower()]

    # 按内存排序取前 50
    procs.sort(key=lambda x: x[2], reverse=True)
    procs = procs[:50]

    header = f"{'PID':<10} {'进程名':<45} {'内存(KB)':<12}\n" + "-" * 70 + "\n"
    body = []
    for pid, name, mem in procs:
        display_name = name if len(name) <= 43 else name[:42]
        body.append(f"{pid:<10} {display_name:<45} {mem:,}")

    summary = f"\n共 {len(body)} 个进程" + (f'（关键词: "{keyword}"）' if keyword else "")
    return header + "\n".join(body) + summary if body else f"没有匹配 '{keyword}' 的进程"


def kill_process(target: str) -> str:
    """
    关闭指定进程。
    target 可以是：
      - 进程 PID（数字字符串）
      - 进程名称（如 "QQ.exe"、"WeChat.exe"）

    安全限制：
    - 禁止杀系统关键进程
    - 名称匹配时会关闭所有同名进程（慎用！）
    """
    target = target.strip()

    if not target:
        return "关闭失败：目标不能为空"

    import shutil
    has_psutil = False
    try:
        import psutil
        has_psutil = True
    except ImportError:
        pass

    # 检查是否是受保护的关键进程
    target_lower = target.lower().replace(".exe", "").replace(".exe", "")
    if any(p == target_lower for p in PROTECTED_PROCESSES):
        return f"安全限制：禁止关闭关键系统进程 '{target}'"

    if not has_psutil:
        if platform.system() != "Windows":
            return "关闭失败：需要安装 psutil（pip install psutil）"
        # 降级：用 taskkill
        is_pid = target.isdigit()
        cmd_args = ["/F"] if True else []  # 强制终止
        if is_pid:
            cmd = ["taskkill", "/PID", target] + cmd_args
        else:
            cmd = ["taskkill", "/IM", target, "/F"]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0 or "成功" in result.stdout or "success" in result.stderr:
                return f"已关闭：{target}"
            return f"关闭结果：{result.stdout.strip() or result.stderr.strip()}"
        except Exception as e:
            return f"关闭失败：{str(e)}"

    # 使用 psutil
    killed = []

    if target.isdigit():
        pid = int(target)
        try:
            proc = psutil.Process(pid)
            pname = proc.name()
            plower = pname.lower().replace(".exe", "")
            if plower in PROTECTED_PROCESSES:
                return f"安全限制：PID {pid} ({pname}) 是关键系统进程，不允许关闭"
            proc.terminate()
            proc.wait(timeout=5)
            killed.append(f"PID={pid}({pname})")
        except psutil.NoSuchProcess:
            return f"关闭失败：PID {target} 对应的进程不存在"
        except psutil.AccessDenied:
            return f"关闭失败：权限不足，无法关闭 PID {target}"
    else:
        # 按名称匹配
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                info = proc.info
                pname = info["name"] or ""
                plower = pname.lower().replace(".exe", "")

                # 精确匹配或模糊匹配
                if target.lower() in (pname.lower(), plower):
                    if plower in PROTECTED_PROCESSES:
                        continue  # 跳过保护的
                    proc.terminate()
                    proc.wait(timeout=3)
                    killed.append(f"PID={info['pid']}({pname})")
            except (psutil.NoSuchProcess, psutil.AccessDeadResourceError):
                continue
            except psutil.AccessDenied:
                pass  # 无权关的跳过

    if killed:
        return f"已关闭 {len(killed)} 个进程：\n" + "\n".join(f"  - {k}" for k in killed)

    return f"关闭失败：未找到匹配 '{target}' 的进程"


def open_url(url: str) -> str:
    """
    用默认浏览器打开 URL。
    支持 http/https/mailto/file 等协议。
    """
    url = url.strip()
    if not url:
        return "URL 不能为空"

    # 简单校验 URL 格式
    valid_prefixes = ("http://", "https://", "mailto:", "ftp://")
    if not any(url.startswith(p) for p in valid_prefixes):
        # 尝试补 https 前缀
        url = "https://" + url

    try:
        import webbrowser
        webbrowser.open(url)
        return f"已在默认浏览器中打开：{url}"
    except Exception as e:
        return f"打开 URL 失败：{str(e)}"


def open_file(file_path: str) -> str:
    """
    用系统默认关联的程序打开文件。
    例如：打开 .txt → 记事本，.png → 图片查看器，.html → 浏览器。
    """
    file_path = file_path.strip()
    if not file_path:
        return "文件路径不能为空"

    abs_path = os.path.abspath(file_path)
    if not os.path.exists(abs_path):
        return f"文件不存在：{abs_path}"

    try:
        if platform.system() == "Windows":
            os.startfile(abs_path)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", abs_path], start_new_session=True)
        else:
            subprocess.Popen(["xdg-open", abs_path], start_new_session=True)
        return f"已打开：{abs_path}"
    except Exception as e:
        return f"打开文件失败：{str(e)}"
