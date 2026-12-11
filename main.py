# -*- coding: utf-8 -*-
"""
نقطه شروع اصلی پروژه.

این فایل دو چیز را همزمان اجرا می‌کند:
1. یک ربات معمولی (login_bot.py) که با توکن BotFather کار می‌کند و مسئول
   گرفتن شماره/کد/رمز و فعال‌سازی اولیه‌ی اکانت شماست.
2. خودِ سلف‌بات (روی اکانت شخصی شما) که بعد از لاگین موفق، خودکار فعال می‌شود.

اگر از قبل SESSION_STRING را در Variables گذاشته باشید، سلف‌بات همان لحظه‌ی
اجرا مستقیم فعال می‌شود و نیازی به تکرار لاگین نیست؛ در غیر این صورت باید یک‌بار
به ربات BOT_TOKEN پیام /start بدهید.

اجرا: python main.py
"""

import asyncio
import logging

from telethon import TelegramClient
from telethon.sessions import StringSession

import db
import handlers
import scheduler
import login_bot
from config import API_ID, API_HASH, SESSION_STRING

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# نگه‌داری وضعیت سلف‌بات در حال اجرا برای امکان قطع/راه‌اندازی مجدد
_runtime = {"client": None, "scheduler_task": None}


async def start_userbot(session_string):
    """سلف‌بات را با این session_string (دوباره) راه‌اندازی می‌کند."""
    await stop_userbot()

    client = TelegramClient(StringSession(session_string), API_ID, API_HASH)
    await client.start()
    me = await client.get_me()
    logger.info("سلف‌بات وارد اکانت شد: %s %s (%s)", me.first_name or "", me.last_name or "", me.id)

    await handlers.setup(client)
    task = asyncio.create_task(scheduler.run(client))

    _runtime["client"] = client
    _runtime["scheduler_task"] = task


async def stop_userbot():
    if _runtime["scheduler_task"]:
        _runtime["scheduler_task"].cancel()
        _runtime["scheduler_task"] = None
    if _runtime["client"]:
        try:
            await _runtime["client"].disconnect()
        except Exception:
            pass
        _runtime["client"] = None


async def main():
    db.init_db()

    app = login_bot.build_app(on_login_success=start_userbot)
    app.bot_data["disconnect_userbot"] = stop_userbot

    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    logger.info("ربات لاگین (کنترلی) در حال اجراست...")

    session_string = SESSION_STRING or db.get_setting("session_string", "")
    if session_string:
        await start_userbot(session_string)
        logger.info("سلف‌بات با session ذخیره‌شده فعال شد.")
    else:
        logger.info("هنوز لاگین انجام نشده. به ربات کنترلی خود پیام /start بدهید.")

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
