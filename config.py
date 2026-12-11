# -*- coding: utf-8 -*-
"""
تنظیمات ربات از طریق متغیرهای محیطی (Environment Variables) خوانده می‌شوند.

این متغیرها را در پنل Railway در بخش Variables تنظیم کنید:

API_ID              -> از my.telegram.org گرفته می‌شود (اجباری)
API_HASH            -> از my.telegram.org گرفته می‌شود (اجباری)
BOT_TOKEN           -> توکن یک ربات معمولی که از @BotFather گرفته‌اید؛ همین ربات
                        فرآیند لاگین (شماره → کد → رمز دومرحله‌ای در صورت نیاز) را
                        به‌صورت مکالمه از شما می‌پرسد (اجباری)
ADMIN_TELEGRAM_ID   -> آیدی عددی تلگرام شما؛ فقط همین آیدی اجازه دارد با ربات بالا
                        وارد اکانت شود. این یک محافظت امنیتی است تا افراد دیگر
                        نتوانند از طریق این ربات وارد اکانتشان بشوند و کد را به شما
                        لو بدهند (اجباری)
SESSION_STRING      -> اختیاری. اگر از قبل با login.py یک Session String ساخته‌اید
                        می‌توانید مستقیم همینجا بدهید تا نیازی به لاگین از طریق ربات
                        نباشد. اگر خالی بماند، اولین بار باید با ربات بالا لاگین کنید.
DB_PATH             -> مسیر فایل دیتابیس (اختیاری - پیش‌فرض userbot.db)
"""

import os

API_ID_RAW = os.environ.get("API_ID", "").strip()
API_HASH = os.environ.get("API_HASH", "").strip()
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_TELEGRAM_ID_RAW = os.environ.get("ADMIN_TELEGRAM_ID", "").strip()
SESSION_STRING = os.environ.get("SESSION_STRING", "").strip()
DB_PATH = os.environ.get("DB_PATH", "userbot.db").strip()

if not API_ID_RAW or not API_HASH:
    raise RuntimeError(
        "متغیرهای API_ID و API_HASH تنظیم نشده‌اند. آن‌ها را از my.telegram.org بگیرید و در Railway اضافه کنید."
    )

try:
    API_ID = int(API_ID_RAW)
except ValueError:
    raise RuntimeError("مقدار API_ID باید یک عدد باشد.")

if not BOT_TOKEN:
    raise RuntimeError(
        "متغیر BOT_TOKEN تنظیم نشده است. یک ربات از @BotFather بسازید و توکنش را در Railway اضافه کنید."
    )

if not ADMIN_TELEGRAM_ID_RAW or not ADMIN_TELEGRAM_ID_RAW.lstrip("-").isdigit():
    raise RuntimeError(
        "متغیر ADMIN_TELEGRAM_ID تنظیم نشده یا نامعتبر است. آیدی عددی تلگرام خودتان را قرار دهید "
        "(مثلاً با پیام دادن به @userinfobot می‌توانید آن را پیدا کنید)."
    )

ADMIN_TELEGRAM_ID = int(ADMIN_TELEGRAM_ID_RAW)
