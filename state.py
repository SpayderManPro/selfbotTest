# -*- coding: utf-8 -*-
"""
مدیریت وضعیت مکالمه (Conversation State) برای دستورات دومرحله‌ای، مثل
«تنظیم زمان تبلیغ گروه» که بعد از دستور، منتظر یک عدد در پیام بعدی می‌ماند.

کلید این دیکشنری، آیدی عددی فرستنده‌ی دستور است (خود شما یا یکی از ادمین‌ها).
"""

_states = {}


def set_state(telegram_id, action, data=None):
    _states[telegram_id] = {"action": action, "data": data or {}}


def get_state(telegram_id):
    return _states.get(telegram_id)


def clear_state(telegram_id):
    _states.pop(telegram_id, None)


# کول‌داون ساده برای پاسخ خودکار منشی، تا برای هر پیام کاربر جواب تکراری نفرستد.
# ساختار: {telegram_id: last_reply_timestamp}
_secretary_cooldown = {}

SECRETARY_COOLDOWN_SECONDS = 300  # ۵ دقیقه


def can_send_secretary_reply(telegram_id):
    import time
    last = _secretary_cooldown.get(telegram_id, 0)
    if time.time() - last >= SECRETARY_COOLDOWN_SECONDS:
        return True
    return False


def mark_secretary_replied(telegram_id):
    import time
    _secretary_cooldown[telegram_id] = time.time()
