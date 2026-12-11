# -*- coding: utf-8 -*-
"""
تمام توابع مربوط به دیتابیس (SQLite) در این فایل قرار دارند.
"""

import sqlite3
import time
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            telegram_id INTEGER PRIMARY KEY
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ad_groups (
            chat_id INTEGER PRIMARY KEY,
            chat_title TEXT,
            enabled INTEGER NOT NULL DEFAULT 0,
            source_chat_id INTEGER,
            source_msg_id INTEGER,
            interval_minutes INTEGER NOT NULL DEFAULT 60,
            last_sent_at INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS advanced_qa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS muted_users (
            telegram_id INTEGER PRIMARY KEY,
            muted_at INTEGER NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS anti_group (
            chat_id INTEGER PRIMARY KEY,
            chat_title TEXT,
            enabled INTEGER NOT NULL DEFAULT 1
        )
    """)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Settings (key/value ساده)
# ---------------------------------------------------------------------------

def set_setting(key, value):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


def get_setting(key, default=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return row["value"] if row else default


# ---------------------------------------------------------------------------
# ادمین‌های اضافه (غیر از خود مالک اکانت)
# ---------------------------------------------------------------------------

def add_admin(telegram_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO admins (telegram_id) VALUES (?)", (telegram_id,))
    conn.commit()
    conn.close()


def remove_admin(telegram_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM admins WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()


def list_admins():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT telegram_id FROM admins")
    rows = cur.fetchall()
    conn.close()
    return [r["telegram_id"] for r in rows]


def is_extra_admin(telegram_id):
    return telegram_id in list_admins()


# ---------------------------------------------------------------------------
# تبلیغ در گروه (هر گروه به‌صورت مستقل تنظیم می‌شود)
# ---------------------------------------------------------------------------

def upsert_ad_group_source(chat_id, chat_title, source_chat_id, source_msg_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM ad_groups WHERE chat_id = ?", (chat_id,))
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE ad_groups SET chat_title = ?, source_chat_id = ?, source_msg_id = ? WHERE chat_id = ?",
            (chat_title, source_chat_id, source_msg_id, chat_id),
        )
    else:
        cur.execute(
            "INSERT INTO ad_groups (chat_id, chat_title, enabled, source_chat_id, source_msg_id, interval_minutes, last_sent_at) "
            "VALUES (?, ?, 0, ?, ?, 60, NULL)",
            (chat_id, chat_title, source_chat_id, source_msg_id),
        )
    conn.commit()
    conn.close()


def set_ad_group_enabled(chat_id, enabled):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE ad_groups SET enabled = ? WHERE chat_id = ?", (1 if enabled else 0, chat_id))
    conn.commit()
    conn.close()


def set_ad_group_interval(chat_id, minutes):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE ad_groups SET interval_minutes = ? WHERE chat_id = ?", (minutes, chat_id))
    conn.commit()
    conn.close()


def update_ad_group_last_sent(chat_id, ts):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE ad_groups SET last_sent_at = ? WHERE chat_id = ?", (ts, chat_id))
    conn.commit()
    conn.close()


def get_ad_group(chat_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM ad_groups WHERE chat_id = ?", (chat_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_ad_groups():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM ad_groups")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_enabled_ad_groups():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM ad_groups WHERE enabled = 1")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# منشی پیشرفته (پرسش و پاسخ)
# ---------------------------------------------------------------------------

def add_qa(question, answer):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO advanced_qa (question, answer) VALUES (?, ?)", (question, answer))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def list_qa():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM advanced_qa ORDER BY id")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_qa_by_question(question):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM advanced_qa WHERE question = ?", (question,))
    deleted = cur.rowcount
    conn.commit()
    conn.close()
    return deleted


def clear_qa():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM advanced_qa")
    conn.commit()
    conn.close()


def find_qa_answer(text):
    text_lower = text.lower()
    for qa in list_qa():
        if qa["question"].strip().lower() in text_lower:
            return qa["answer"]
    return None


# ---------------------------------------------------------------------------
# سکوت (Mute) - نادیده گرفتن پاسخ خودکار منشی برای این کاربران
# ---------------------------------------------------------------------------

def add_mute(telegram_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO muted_users (telegram_id, muted_at) VALUES (?, ?)",
        (telegram_id, int(time.time())),
    )
    conn.commit()
    conn.close()


def remove_mute(telegram_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM muted_users WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()


def clear_mute():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM muted_users")
    conn.commit()
    conn.close()


def list_mute():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT telegram_id FROM muted_users")
    rows = cur.fetchall()
    conn.close()
    return [r["telegram_id"] for r in rows]


def is_muted(telegram_id):
    return telegram_id in list_mute()


# ---------------------------------------------------------------------------
# آنتی گروه (حفاظت گروه در برابر لینک/اسپم)
# ---------------------------------------------------------------------------

def set_antigroup(chat_id, chat_title, enabled):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM anti_group WHERE chat_id = ?", (chat_id,))
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE anti_group SET enabled = ?, chat_title = ? WHERE chat_id = ?",
            (1 if enabled else 0, chat_title, chat_id),
        )
    else:
        cur.execute(
            "INSERT INTO anti_group (chat_id, chat_title, enabled) VALUES (?, ?, ?)",
            (chat_id, chat_title, 1 if enabled else 0),
        )
    conn.commit()
    conn.close()


def remove_antigroup(chat_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM anti_group WHERE chat_id = ?", (chat_id,))
    conn.commit()
    conn.close()


def is_antigroup_enabled(chat_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT enabled FROM anti_group WHERE chat_id = ?", (chat_id,))
    row = cur.fetchone()
    conn.close()
    return bool(row and row["enabled"])


def list_antigroup():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM anti_group WHERE enabled = 1")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]
