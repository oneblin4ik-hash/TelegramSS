"""SQLite-хранилище заявок.

На serverless (Vercel) файловая система только для чтения, кроме /tmp,
и /tmp не переживает «холодные старты». Поэтому БД — лучшее усилие
(best-effort), а основной канал доставки заявок — личное сообщение владельцу.
Путь можно переопределить переменной окружения DB_PATH.
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

# По умолчанию: /tmp на Vercel, иначе — рядом с проектом для локального запуска.
_default = "/tmp/leads.db" if os.getenv("VERCEL") else str(Path(__file__).resolve().parent.parent / "leads.db")
DB_PATH = Path(os.getenv("DB_PATH", _default))


def init_db() -> None:
    """Создаёт таблицу заявок, если её ещё нет."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                user_id INTEGER,
                username TEXT,
                name TEXT,
                age INTEGER,
                height REAL,
                weight REAL,
                goal REAL,
                activity REAL,
                pain TEXT,
                maintenance INTEGER,
                loss_min INTEGER,
                loss_max INTEGER,
                protein_min INTEGER,
                protein_max INTEGER,
                weeks INTEGER,
                request_type TEXT,
                contact TEXT
            )
            """
        )
        conn.commit()


def save_lead(data: dict) -> str:
    """Сохраняет заявку. Возвращает строку времени создания (для уведомления)."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO leads (
                created_at, user_id, username, name, age, height, weight, goal,
                activity, pain, maintenance, loss_min, loss_max, protein_min,
                protein_max, weeks, request_type, contact
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                created_at,
                data.get("user_id"),
                data.get("username"),
                data.get("name"),
                data.get("age"),
                data.get("height"),
                data.get("weight"),
                data.get("goal"),
                data.get("activity"),
                data.get("pain"),
                data.get("maintenance"),
                data.get("loss_min"),
                data.get("loss_max"),
                data.get("protein_min"),
                data.get("protein_max"),
                data.get("weeks"),
                data.get("request_type"),
                data.get("contact"),
            ),
        )
        conn.commit()
    return created_at
