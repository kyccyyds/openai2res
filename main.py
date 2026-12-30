"""
Codex API Proxy - OpenAI Codex Local Proxy Service
Author: Yang Keming (Jiaxing Nanhu University) - ykm946b@gmail.com
Licensed under the GNU Affero General Public License v3.0 (AGPL-3.0-only).
"""

import atexit
import logging
import signal
import sys
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI

from config import load_and_validate_config, MSG
from codex_manager import check_codex_running, CodexConfigManager
from routes import create_routes

# Load config
config = load_and_validate_config()
ENABLE_LOGGING = config.get("enable_logging", False)

# Setup logging
logger = logging.getLogger("proxy")
if ENABLE_LOGGING:
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"proxy_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(log_file, encoding="utf-8"), logging.StreamHandler()],
    )
    logger.setLevel(logging.DEBUG)
else:
    logging.basicConfig(level=logging.WARNING)
    logger.setLevel(logging.WARNING)

# Codex config manager
codex_config = CodexConfigManager()
atexit.register(lambda: codex_config.restore())
signal.signal(signal.SIGINT, lambda s, f: (print(MSG["exit_signal"]), codex_config.restore(), print(MSG["config_restored"]), sys.exit(0)))

# FastAPI app
app = FastAPI(title="Codex API Proxy")
create_routes(config)

from routes import router
app.include_router(router)


def main():
    import uvicorn

    print("=" * 60)
    print(f"  {MSG['title']}")
    print(f"  {MSG['author']}")
    print(f"  Author: Yang Keming (Jiaxing Nanhu University)")
    print(f"  {MSG['email']}")
    print("=" * 60)
    print(f"  {MSG['free_notice']}")
    print(f"  {MSG['free_notice2']}")
    print("=" * 60)

    print(f"\n{MSG['step1']}")
    if check_codex_running():
        print(f"\n{'='*60}")
        print(f"  {MSG['codex_running']}")
        print(f"  {MSG['codex_running_hint']}")
        print("=" * 60)
        sys.exit(1)
    print(f"  {MSG['codex_not_running']} OK")

    print(f"\n{MSG['step2']}")
    codex_config.backup_and_setup(config["api_key"], config.get("local_port", 8080))

    port = config.get("local_port", 8080)
    print(f"\n{MSG['step3']}")
    print(f"\n{'='*60}")
    print(f"  {MSG['config_done']}")
    print(f"  {MSG['proxy_addr']}: http://127.0.0.1:{port}")
    print(f"  {MSG['target_addr']}: {config['target_base_url']}/chat/completions")
    print(f"  {MSG['target_model']}: {config.get('target_model', 'gpt-3.5-turbo')}")
    print(f"  {MSG['logging_status']}: {MSG['logging_on'] if ENABLE_LOGGING else MSG['logging_off']}")
    print("-" * 60)
    print(f"  {MSG['important']}")
    print(f"  {MSG['exit_hint']}")
    print(f"  {MSG['exit_hint2']}")
    print(f"  {MSG['exit_warning']}")
    print("=" * 60 + "\n")

    uvicorn.run(app, host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
