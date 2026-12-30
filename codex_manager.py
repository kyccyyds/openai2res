"""
Codex 配置备份/恢复、进程检测
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

from config import MSG

CODEX_DIR = Path.home() / ".codex"
BACKUP_DIR = Path(__file__).parent / "backups"


def check_codex_running() -> bool:
    try:
        for name in ["codex.exe", "Codex Desktop.exe"]:
            result = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {name}", "/NH"],
                capture_output=True, text=True, shell=True
            )
            if name in result.stdout:
                return True
        return False
    except Exception:
        return False


def _upsert_provider_base_url(existing: str, base_url: str, section: str = "model_providers.Mimo",
                              display_name: str = "mimo-v2.5-pro") -> str:
    header_re = re.compile(rf'(?m)^\[{re.escape(section)}\]\s*$')
    match = header_re.search(existing)
    if not match:
        prefix = existing.rstrip()
        block = f'[{section}]\nname = "{display_name}"\nbase_url = "{base_url}"\nwire_api = "responses"\n'
        return f'{prefix}\n\n{block}' if prefix else block

    body_start = match.end()
    next_section = re.search(r'(?m)^\[', existing[body_start:])
    body_end = body_start + next_section.start() if next_section else len(existing)
    section_body = existing[body_start:body_end]
    base_url_re = re.compile(r'(?m)^(\s*base_url\s*=\s*)"[^"]*"')
    if base_url_re.search(section_body):
        new_body = base_url_re.sub(lambda m: f'{m.group(1)}"{base_url}"', section_body, count=1)
    else:
        new_body = f'\nbase_url = "{base_url}"' + section_body
    return existing[:body_start] + new_body + existing[body_end:]


class CodexConfigManager:
    def __init__(self):
        self.auth_backup = None
        self.config_backup = None
        self.is_configured = False

    def backup_and_setup(self, api_key: str, local_port: int):
        CODEX_DIR.mkdir(exist_ok=True)
        BACKUP_DIR.mkdir(exist_ok=True)

        auth_path = CODEX_DIR / "auth.json"
        if auth_path.exists():
            self.auth_backup = BACKUP_DIR / "auth.json.bak"
            shutil.copy2(auth_path, self.auth_backup)
            print(f"  {MSG['backup_done']}: {auth_path}")

        config_path = CODEX_DIR / "config.toml"
        if config_path.exists():
            self.config_backup = BACKUP_DIR / "config.toml.bak"
            shutil.copy2(config_path, self.config_backup)
            print(f"  {MSG['backup_done']}: {config_path}")

        with open(auth_path, "w", encoding="utf-8") as f:
            json.dump({"OPENAI_API_KEY": api_key}, f, indent=2)

        base_url = f"http://127.0.0.1:{local_port}/v1"
        existing = ""
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                existing = f.read()

        updated = _upsert_provider_base_url(existing, base_url)

        with open(config_path, "w", encoding="utf-8") as f:
            f.write(updated)

        self.is_configured = True

    def restore(self):
        if not self.is_configured:
            return
        print(MSG["restoring"])
        if self.auth_backup and self.auth_backup.exists():
            shutil.copy2(self.auth_backup, CODEX_DIR / "auth.json")
            print(f"  {MSG['restored']}: auth.json")
        if self.config_backup and self.config_backup.exists():
            shutil.copy2(self.config_backup, CODEX_DIR / "config.toml")
            print(f"  {MSG['restored']}: config.toml")
        self.is_configured = False
