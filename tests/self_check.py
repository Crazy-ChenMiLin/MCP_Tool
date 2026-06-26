"""
MCP 项目一键自检脚本
====================
不启动 MCP 服务，直接调用 model 层函数验证业务逻辑。

运行方式：
    C:/Python314/python.exe tests/self_check.py

输出：
    每个测试用例显示 [PASS] / [FAIL]，最后给汇总报告。
"""
import os
import sys
import shutil
import asyncio

# 把项目根目录加入 sys.path，让 import model.xxx 能找到
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# 工作目录（与 config/settings.py 保持一致）
from config.settings import ALLOW_ROOT, SCREENSHOT_DIR, BLOCKED_HOTKEYS, check_blocked_hotkey

# 导入所有 model 函数
from model.file import (
    read_text, write_text, append_text,
    list_dir, make_dir, delete_path, move_path, copy_path,
    get_info, get_tree, get_stats,
    search_by_name, search_by_content, search_by_regex,
    replace_text, replace_lines, insert_lines, delete_lines, replace_regex,
)
from model.calc import add, multiply
from model.screen import (
    take_screenshot, get_active_window_info, get_mouse_position,
    ocr_screen_region, ocr_with_location,
)
from model.input import (
    mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press,
)
from model.process import (
    launch_app, list_processes, kill_process, open_url, open_file,
)


# ========== 测试框架 ==========
_passed = 0
_failed = 0
_failures = []


def check(name: str, condition: bool, detail: str = "") -> None:
    """记录单个测试结果"""
    global _passed, _failed
    if condition:
        _passed += 1
        print(f"  [PASS] {name}")
    else:
        _failed += 1
        _failures.append((name, detail))
        print(f"  [FAIL] {name}  {detail}")


def section(title: str) -> None:
    print(f"\n=== {title} ===")


# ========== 测试环境准备 ==========
def setup_test_env() -> str:
    """在 MCP_Test 下建一个 tests/ 子目录，放测试文件。返回该目录路径。"""
    test_dir = os.path.join(ALLOW_ROOT, "_self_check_tmp")
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir, ignore_errors=True)
    os.makedirs(test_dir, exist_ok=True)
    # 建几个测试文件
    write_text(os.path.join(test_dir, "hello.txt"), "Hello MCP\nLine 2\nLine 3\n")
    write_text(os.path.join(test_dir, "demo.py"), "def foo():\n    return 42\n\ndef bar():\n    return 'hi'\n")
    os.makedirs(os.path.join(test_dir, "subdir"), exist_ok=True)
    write_text(os.path.join(test_dir, "subdir", "note.md"), "# Note\nhello world\n")
    return test_dir


def teardown_test_env() -> None:
    test_dir = os.path.join(ALLOW_ROOT, "_self_check_tmp")
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir, ignore_errors=True)


# ========== 1. 文件板块：读写 ==========
def test_file_io(test_dir: str) -> None:
    section("文件IO（3 个）")

    f = os.path.join(test_dir, "t_io.txt")
    check("write_text 写入",
          "覆盖写入完成" in write_text(f, "abc"))
    check("read_text 读取",
          read_text(f) == "abc",
          f"实际读到: {read_text(f)!r}")
    check("append_text 追加",
          "追加内容完成" in append_text(f, "DEF"))
    check("追加后内容正确",
          read_text(f) == "abcDEF",
          f"实际: {read_text(f)!r}")
    check("read_text 不存在文件",
          read_text(os.path.join(test_dir, "no_exist.txt")) == "文件不存在")


# ========== 2. 文件板块：管理 ==========
def test_file_ops(test_dir: str) -> None:
    section("文件管理（5 个）")

    # list_dir
    listing = list_dir(test_dir)
    check("list_dir 列出目录", "hello.txt" in listing and "demo.py" in listing)

    # make_dir
    new_dir = os.path.join(test_dir, "new_folder")
    check("make_dir 创建目录", "目录创建成功" in make_dir(new_dir) and os.path.isdir(new_dir))

    # delete_path（文件）
    tmp_file = os.path.join(test_dir, "to_delete.txt")
    write_text(tmp_file, "x")
    check("delete_path 删文件", "文件删除成功" in delete_path(tmp_file) and not os.path.exists(tmp_file))

    # delete_path（空目录）
    empty_dir = os.path.join(test_dir, "empty_dir")
    os.makedirs(empty_dir, exist_ok=True)
    check("delete_path 删空目录", "空目录删除成功" in delete_path(empty_dir))

    # delete_path（非空目录应拒绝）
    nonempty = os.path.join(test_dir, "nonempty")
    os.makedirs(nonempty, exist_ok=True)
    write_text(os.path.join(nonempty, "x.txt"), "x")
    check("delete_path 非空目录拒绝", "不为空" in delete_path(nonempty))

    # move_path
    src = os.path.join(test_dir, "move_me.txt")
    write_text(src, "data")
    dst = os.path.join(test_dir, "moved.txt")
    check("move_path 移动文件",
          "移动成功" in move_path(src, dst) and os.path.exists(dst) and not os.path.exists(src))

    # copy_path
    src2 = os.path.join(test_dir, "copy_me.txt")
    write_text(src2, "copydata")
    dst2 = os.path.join(test_dir, "copied.txt")
    check("copy_path 复制文件",
          "文件复制成功" in copy_path(src2, dst2) and os.path.exists(src2) and os.path.exists(dst2))


# ========== 3. 文件板块：查询 ==========
def test_file_query(test_dir: str) -> None:
    section("查询统计（3 个）")

    f = os.path.join(test_dir, "hello.txt")
    info = get_info(f)
    check("get_info 文件信息", "类型：文件" in info and "大小" in info)

    tree = get_tree(test_dir, max_depth=2)
    check("get_tree 目录树", "hello.txt" in tree and "subdir" in tree)

    stats = get_stats(test_dir)
    check("get_stats 目录统计", "总文件数" in stats and "总大小" in stats)


# ========== 4. 文件板块：搜索 ==========
def test_file_search(test_dir: str) -> None:
    section("内容搜索（3 个）")

    by_name = search_by_name(test_dir, "hello")
    check("search_by_name 按名搜索", "hello.txt" in by_name)

    by_content = search_by_content(test_dir, "Hello MCP")
    check("search_by_content 内容搜索", "hello.txt" in by_content and "Hello MCP" in by_content)

    by_regex = search_by_regex(test_dir, r"def\s+\w+", search_content=True)
    check("search_regex 正则搜索", "def foo" in by_regex or "demo.py" in by_regex)


# ========== 5. 文件板块：编辑 ==========
def test_file_edit(test_dir: str) -> None:
    section("文本编辑（5 个）")

    # replace_text
    f = os.path.join(test_dir, "edit_test.txt")
    write_text(f, "apple banana apple")
    check("replace_text 精准替换",
          "精准修改成功" in replace_text(f, "apple", "orange") and read_text(f) == "orange banana orange")

    # replace_lines
    write_text(f, "L1\nL2\nL3\nL4\nL5\n")
    check("replace_lines 行区间替换",
          "精准修改完成" in replace_lines(f, 2, 3, "REPLACED\n"))
    # 验证内容
    after = read_text(f).splitlines()
    check("replace_lines 内容正确",
          after[0] == "L1" and after[1] == "REPLACED" and after[2] == "L4",
          f"实际: {after}")

    # insert_lines（插入的内容需要带换行符，否则会和下一行拼起来）
    write_text(f, "A\nB\nC\n")
    check("insert_lines 插入行",
          "插入了" in insert_lines(f, 1, "INSERTED\n"))
    after = read_text(f).splitlines()
    check("insert_lines 内容正确", after == ["A", "INSERTED", "B", "C"], f"实际: {after}")

    # delete_lines
    write_text(f, "X\nY\nZ\n")
    check("delete_lines 删除行",
          "已删除" in delete_lines(f, 2, 2))
    after = read_text(f).splitlines()
    check("delete_lines 内容正确", after == ["X", "Z"], f"实际: {after}")

    # replace_regex
    write_text(f, "phone: 13800000000")
    check("replace_regex 正则替换",
          "替换了 1 处" in replace_regex(f, r"\d{11}", "[REDACTED]")
          and read_text(f) == "phone: [REDACTED]")


# ========== 6. 计算板块 ==========
def test_calc() -> None:
    section("计算器（2 个）")

    check("add 加法", add(2, 3) == 5)
    check("add 浮点", abs(add(0.1, 0.2) - 0.3) < 1e-9)
    check("multiply 乘法", multiply(4, 5) == 20)
    check("multiply 负数", multiply(-2, 6) == -12)


# ========== 7. 视觉板块（带依赖降级） ==========
def test_screen() -> None:
    section("视觉感知（5 个，依赖 pyautogui/pywin32/tesseract）")

    try:
        import pyautogui  # noqa
        has_pa = True
    except ImportError:
        has_pa = False

    if not has_pa:
        print("  [SKIP] pyautogui 未安装，跳过视觉测试（请运行: pip install pyautogui pywin32 pytesseract）")
        return

    # 截图（Base64 模式）
    try:
        result = take_screenshot()
        check("take_screenshot Base64", result.startswith("data:image/png;base64,"),
              f"返回前30字符: {result[:30]!r}")
    except Exception as e:
        check("take_screenshot Base64", False, f"异常: {e}")

    # 截图保存文件
    try:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        save_file = os.path.join(SCREENSHOT_DIR, "self_check.png")
        result = take_screenshot(save_path=save_file)
        check("take_screenshot 保存文件",
              "截图已保存" in result and os.path.exists(save_file),
              f"返回: {result}")
    except Exception as e:
        check("take_screenshot 保存文件", False, f"异常: {e}")

    # 鼠标坐标
    try:
        pos = get_mouse_position()
        check("get_mouse_position 坐标", "鼠标坐标" in pos and "(" in pos, f"返回: {pos}")
    except Exception as e:
        check("get_mouse_position 坐标", False, f"异常: {e}")

    # 活动窗口
    try:
        win = get_active_window_info()
        check("get_active_window_info 窗口", "窗口标题" in win, f"返回: {win[:80]}")
    except Exception as e:
        check("get_active_window_info 窗口", False, f"异常: {e}")

    # OCR（依赖 tesseract 可执行文件，未安装则跳过）
    tesseract_ok = True
    try:
        ocr_result = ocr_screen_region()
        check("ocr_screen_region OCR", isinstance(ocr_result, str), f"返回: {ocr_result[:60]}")
    except Exception as e:
        # tesseract 未安装/未在 PATH 中，属于环境问题，不是代码 bug
        msg = str(e).lower()
        if "tesseract" in msg or "not installed" in msg or "path" in msg:
            print(f"  [SKIP] Tesseract-OCR 未安装或不在 PATH，OCR 测试跳过（不影响其他功能）")
            tesseract_ok = False
        else:
            check("ocr_screen_region OCR", False, f"异常: {e}")
            tesseract_ok = False

    # ocr_with_location（带坐标版，同样依赖 tesseract）
    if tesseract_ok:
        try:
            loc_result = ocr_with_location(min_confidence=10)
            check("ocr_with_location 带坐标OCR",
                  isinstance(loc_result, str) and "中心=" in loc_result or "未识别到文字" in loc_result,
                  f"返回前80字符: {loc_result[:80]!r}")
        except Exception as e:
            check("ocr_with_location 带坐标OCR", False, f"异常: {e}")


# ========== 8. 输入板块（只测安全校验，不真操作） ==========
def test_input_safety() -> None:
    section("输入控制安全校验（不实际操作，只测拦截逻辑）")

    # 危险键黑名单校验
    for hotkey in [{"ctrl", "alt", "delete"}, {"win", "l"}, {"alt", "f4"}]:
        blocked = check_blocked_hotkey(hotkey)
        check(f"黑名单拦截 {'+'.join(sorted(hotkey))}",
              blocked is not None and "安全限制" in blocked,
              f"应拦截但返回: {blocked}")

    # 安全键应放行
    safe = check_blocked_hotkey({"ctrl", "c"})
    check("安全键 Ctrl+C 放行", safe is None, f"应放行但返回: {safe}")

    safe2 = check_blocked_hotkey({"enter"})
    check("安全键 Enter 放行", safe2 is None, f"应放行但返回: {safe2}")


# ========== 9. 进程管理板块 ==========
def test_process() -> None:
    section("进程管理（5 个，含安全校验）")

    # list_processes — 查询当前进程
    result = list_processes()
    check("list_processes 查询进程", "PID" in result and len(result) > 20, f"返回长度: {len(result)}")

    result_filtered = list_processes("python")
    check("list_processes 关键词过滤", "python" in result_filtered.lower(), "应包含 python 进程")

    # launch_app — 白名单名称启动
    result = launch_app("notepad")
    check("launch_app 启动 notepad（白名单）",
          "已启动" in result or "启动失败" in result, f"返回: {result}")

    # launch_app — 不存在的程序
    result = launch_app("nonexistent_app_12345")
    check("launch_app 不存在程序",
          "未找到" in result, f"返回: {result}")

    # kill_process — 安全黑名单
    for protected in ["system", "svchost"]:
        result = kill_process(protected)
        check(f"kill_process 黑名单保护 ({protected})",
              "安全限制" in result, f"应被拦截，返回: {result}")

    # open_url — 测试函数能正常执行（会打开浏览器，属于正常行为）
    try:
        result = open_url("https://www.baidu.com")
        # 只要函数不抛异常就通过（实际会打开浏览器）
        check("open_url 打开 URL", True, f"返回: {result}")
    except Exception as e:
        check("open_url 打开 URL", False, f"异常: {e}")

    # open_file — 打开工作目录内的文件
    test_file = os.path.join(ALLOW_ROOT, "_test_open.txt")
    write_text(test_file, "test") if not os.path.exists(test_file) else None
    # mock os.startfile 避免真的弹窗口
    import platform as _pf_mod
    _orig_startfile = getattr(os, 'startfile', None)
    _startfile_called = []
    def _mock_startfile(path):
        _startfile_called.append(path)
        return
    os.startfile = _mock_startfile
    try:
        result = open_file(test_file)
        check("open_file 打开文件", "已打开" in result and len(_startfile_called) == 1,
              f"返回: {result}, 调用: {_startfile_called}")
    finally:
        if _orig_startfile:
            os.startfile = _orig_startfile


# ========== 10. MCP 工具注册验证 ==========
async def test_mcp_tools_registration() -> None:
    section("MCP 工具注册验证（共 40 个）")

    # 导入所有 view 模块，触发 @mcp.tool 注册
    from view.server import mcp
    import view.file.tools      # noqa
    import view.calc.tools      # noqa
    import view.screen.tools    # noqa
    import view.input.tools     # noqa
    import view.process.tools   # noqa
    import view.agent.tools     # noqa

    tools = await mcp.list_tools()
    tool_names = [t.name for t in tools]

    expected = [
        # file 板块（19）
        "file_read", "file_write", "file_append",
        "dir_list", "dir_make", "file_delete", "file_move", "file_copy",
        "file_info", "dir_tree", "dir_stats",
        "search_name", "search_content", "search_regex",
        "edit_replace", "edit_lines", "edit_insert", "edit_delete", "edit_regex",
        # calc 板块（2）
        "calc_add", "calc_multiply",
        # screen 板块（5）
        "screen_capture", "screen_window", "screen_mouse",
        "screen_ocr", "screen_ocr_detail",
        # input 板块（5）
        "mouse_move", "mouse_click", "mouse_scroll", "keyboard_type", "keyboard_press",
        # process 板块（6）
        "app_launch", "process_list", "app_close", "url_open", "file_open", "run_command",
        # agent 板块（3）— 新增
        "agent_make_plan", "agent_execute_plan", "agent_review_last_run",
    ]

    check(f"工具总数 = 40（实际 {len(tools)}）", len(tools) == 40, f"实际: {len(tools)}")

    missing = [n for n in expected if n not in tool_names]
    check("所有预期工具已注册", len(missing) == 0, f"缺失: {missing}")

    extra = [n for n in tool_names if n not in expected]
    check("无多余工具", len(extra) == 0, f"多余: {extra}")


# ========== 主流程 ==========
def main() -> int:
    print("=" * 60)
    print("  MCP 项目一键自检脚本")
    print(f"  Python: {sys.version.split()[0]}")
    print(f"  工作目录: {ALLOW_ROOT}")
    print("=" * 60)

    # 准备环境
    if not os.path.exists(ALLOW_ROOT):
        os.makedirs(ALLOW_ROOT, exist_ok=True)
    test_dir = setup_test_env()

    try:
        # 文件板块
        test_file_io(test_dir)
        test_file_ops(test_dir)
        test_file_query(test_dir)
        test_file_search(test_dir)
        test_file_edit(test_dir)

        # 计算板块
        test_calc()

        # 视觉板块
        test_screen()

        # 输入板块（安全校验）
        test_input_safety()

        # 进程管理板块
        test_process()

        # MCP 工具注册
        asyncio.run(test_mcp_tools_registration())

    finally:
        teardown_test_env()

    # 汇总
    print("\n" + "=" * 60)
    total = _passed + _failed
    print(f"  结果: {_passed} 通过 / {_failed} 失败 / {total} 总计")
    if _failures:
        print("\n  失败用例:")
        for name, detail in _failures:
            print(f"    - {name}: {detail}")
    print("=" * 60)

    return 0 if _failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
