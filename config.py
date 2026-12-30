"""
配置加载、验证、国际化
"""

import json
import os
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "config.json"

REQUIRED_CONFIGS = {
    "local_port": {"type": int, "desc": "本地监听端口 / Local proxy port", "example": 8080},
    "target_base_url": {"type": str, "desc": "目标 API 基础地址 / Target API base URL", "example": "https://api.example.com/v1"},
    "api_key": {"type": str, "desc": "API 密钥 / API key", "example": "sk-xxx"},
    "target_model": {"type": str, "desc": "目标模型名称 / Target model name", "example": "gpt-3.5-turbo"},
}


def get_system_lang() -> str:
    try:
        import ctypes
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        if lang_id in (0x0804, 0x0404, 0x0C04, 0x1404):
            return "zh"
        lang = os.environ.get("LANG", "") or os.environ.get("LC_ALL", "")
        return "zh" if lang.startswith("zh") else "en"
    except Exception:
        return "en"


LANG = get_system_lang()

MESSAGES = {
    "zh": {
        "title": "Codex API Proxy - OpenAI Codex 本地代理服务",
        "author": "作者: 杨可铭 (嘉兴南湖学院)",
        "author_en": "Author: Yang Keming (Jiaxing Nanhu University)",
        "email": "邮箱: ykm946b@gmail.com",
        "free_notice": "【协议】本软件采用 AGPL-3.0-only 协议开源，详见 LICENSE 文件。",
        "free_notice2": "项目地址: https://github.com/kyccyyds/openai2res",
        "step1": "[1/3] 检测 Codex 运行状态...",
        "codex_running": "错误: 检测到 Codex 正在运行！",
        "codex_running_hint": "请先关闭 Codex 应用，然后再运行此程序。",
        "codex_not_running": "Codex 未在运行",
        "step2": "[2/3] 配置 Codex 连接...",
        "step3": "[3/3] 启动代理服务...",
        "config_done": "配置完成！可以打开 Codex 直接体验啦！",
        "proxy_addr": "代理地址",
        "target_addr": "目标地址",
        "target_model": "目标模型",
        "logging_status": "日志记录",
        "logging_on": "已启用",
        "logging_off": "已关闭",
        "important": "!! 重要提示 !!",
        "exit_hint": "退出请务必按 Ctrl+C",
        "exit_hint2": "（将自动恢复 Codex 原始配置）",
        "exit_warning": "切勿直接关闭窗口，否则 Codex 配置将无法恢复！",
        "exit_signal": "\n收到退出信号 (Ctrl+C)，正在清理...",
        "config_restored": "配置已恢复，程序退出。",
        "restoring": "\n正在恢复 Codex 原始配置...",
        "restored": "已恢复",
        "backup_done": "已备份",
    },
    "en": {
        "title": "Codex API Proxy - OpenAI Codex Local Proxy Service",
        "author": "Author: Yang Keming (Jiaxing Nanhu University)",
        "author_en": "",
        "email": "Email: ykm946b@gmail.com",
        "free_notice": "[LICENSE] Open-source under AGPL-3.0-only. See LICENSE for details.",
        "free_notice2": "Repo: https://github.com/kyccyyds/openai2res",
        "step1": "[1/3] Checking Codex status...",
        "codex_running": "Error: Codex is currently running!",
        "codex_running_hint": "Please close Codex first, then run this program.",
        "codex_not_running": "Codex is not running",
        "step2": "[2/3] Configuring Codex connection...",
        "step3": "[3/3] Starting proxy service...",
        "config_done": "Configuration complete! You can now open Codex and enjoy!",
        "proxy_addr": "Proxy Address",
        "target_addr": "Target Address",
        "target_model": "Target Model",
        "logging_status": "Logging",
        "logging_on": "Enabled",
        "logging_off": "Disabled",
        "important": "!! IMPORTANT !!",
        "exit_hint": "Press Ctrl+C to exit properly",
        "exit_hint2": "(Original Codex config will be restored automatically)",
        "exit_warning": "DO NOT close this window directly, or Codex config will be lost!",
        "exit_signal": "\nExit signal received (Ctrl+C), cleaning up...",
        "config_restored": "Config restored. Program exited.",
        "restoring": "\nRestoring original Codex configuration...",
        "restored": "Restored",
        "backup_done": "Backed up",
    }
}

MSG = MESSAGES[LANG]


def validate_config(config: dict) -> list:
    missing = []
    for key, info in REQUIRED_CONFIGS.items():
        if key not in config:
            missing.append(f"  - {key}: {info['desc']}")
    return missing


def load_and_validate_config() -> dict:
    is_zh = LANG == "zh"

    if not CONFIG_PATH.exists():
        print(f"{'错误' if is_zh else 'Error'}: 配置文件不存在 / Config file not found: {CONFIG_PATH}")
        print(json.dumps({k: v["example"] for k, v in REQUIRED_CONFIGS.items()}, indent=2, ensure_ascii=False))
        sys.exit(1)

    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"{'错误' if is_zh else 'Error'}: JSON 格式错误 / Invalid JSON: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"{'错误' if is_zh else 'Error'}: {e}")
        sys.exit(1)

    missing = validate_config(config)
    if missing:
        print(f"{'错误: 缺少必需配置项' if is_zh else 'Error: Missing required fields'}:")
        print("\n".join(missing))
        sys.exit(1)

    return config
