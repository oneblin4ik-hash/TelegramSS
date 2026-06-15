"""FSM-хранилище для serverless: JSON-файл в /tmp.

MemoryStorage не годится для Vercel — каждый апдейт может попасть в новый
процесс, и состояние диалога потеряется. Файл в /tmp переживает соседние
вызовы в рамках одного «тёплого» инстанса. Этого достаточно для короткого
диалога (~2 минуты). На «холодном старте» состояние может сброситься —
для продакшена замени на Upstash Redis / Vercel KV.

Путь можно переопределить переменной окружения FSM_PATH.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StorageKey

FSM_PATH = Path(os.getenv("FSM_PATH", "/tmp/calc_fsm.json"))
_lock = asyncio.Lock()


class JSONFileStorage(BaseStorage):
    """Простое файловое хранилище состояния и данных FSM."""

    @staticmethod
    def _read() -> dict:
        try:
            return json.loads(FSM_PATH.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {}

    @staticmethod
    def _write(store: dict) -> None:
        try:
            FSM_PATH.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
        except Exception:  # noqa: BLE001
            # На read-only FS просто молча игнорируем — диалог деградирует мягко.
            pass

    @staticmethod
    def _key(key: StorageKey) -> str:
        return f"{key.bot_id}:{key.chat_id}:{key.user_id}:{key.destiny}"

    async def set_state(self, key: StorageKey, state: Optional[Any] = None) -> None:
        async with _lock:
            store = self._read()
            k = self._key(key)
            entry = store.get(k, {})
            entry["state"] = state.state if isinstance(state, State) else state
            store[k] = entry
            self._write(store)

    async def get_state(self, key: StorageKey) -> Optional[str]:
        return self._read().get(self._key(key), {}).get("state")

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        async with _lock:
            store = self._read()
            k = self._key(key)
            entry = store.get(k, {})
            entry["data"] = data
            store[k] = entry
            self._write(store)

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        return self._read().get(self._key(key), {}).get("data", {})

    async def close(self) -> None:
        return None
