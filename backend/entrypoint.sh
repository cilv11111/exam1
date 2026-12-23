#!/bin/sh
set -e

echo "等待 MySQL 就绪…"
python - <<'PY'
import asyncio
import os
import sys

import aiomysql

HOST = os.getenv("DB_HOST", "mysql")
PORT = int(os.getenv("DB_PORT", "3306"))
USER = os.getenv("DB_USER", "chatuser")
PASSWORD = os.getenv("DB_PASSWORD", "chatpass")
NAME = os.getenv("DB_NAME", "deepseek_chat")


async def wait_for_mysql() -> bool:
    for attempt in range(60):
        try:
            conn = await aiomysql.connect(
                host=HOST, port=PORT, user=USER, password=PASSWORD, db=NAME
            )
            conn.close()
            print("MySQL 已就绪")
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"第 {attempt + 1} 次连接失败：{exc}")
            await asyncio.sleep(2)
    return False


sys.exit(0 if asyncio.run(wait_for_mysql()) else 1)
PY

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
