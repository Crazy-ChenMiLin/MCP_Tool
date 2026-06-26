"""
LLM 配置读取
============
从 C:\\Users\\26487\\Desktop\\config.txt 读取大模型配置。

config.txt 格式（3 行）：
    第1行: 模型名
    第2行: API 地址
    第3行: API Key
"""
import os

# 配置文件路径
CONFIG_FILE = r"C:\Users\26487\Desktop\config.txt"

# 默认值（配置文件读取失败时用）
_DEFAULT_MODEL = "mimo-v2.5-pro"
_DEFAULT_URL = "https://token-plan-cn.xiaomimimo.com/v1"
_DEFAULT_KEY = ""

# 是否启用 LLM（配置读取成功且 key 不为空时自动启用）
LLM_ENABLE = False
LLM_MODEL = _DEFAULT_MODEL
LLM_BASE_URL = _DEFAULT_URL
LLM_API_KEY = _DEFAULT_KEY
LLM_TIMEOUT = 60
LLM_TEMPERATURE = 0.3
LLM_MAX_TOKENS = 2000


def _load_config() -> None:
    """从 config.txt 读取配置，失败时用默认值"""
    global LLM_ENABLE, LLM_MODEL, LLM_BASE_URL, LLM_API_KEY

    try:
        if not os.path.exists(CONFIG_FILE):
            return

        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

        if len(lines) >= 3:
            LLM_MODEL = lines[0]
            LLM_BASE_URL = lines[1]
            LLM_API_KEY = lines[2]
            # key 不为空就启用
            LLM_ENABLE = bool(LLM_API_KEY)
    except Exception:
        # 读取失败，保持默认值（LLM_ENABLE = False）
        pass


# 模块加载时自动读取
_load_config()
