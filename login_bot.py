# -*- coding: utf-8 -*-
"""
یک ربات معمولی (با توکن BotFather) که فرآیند لاگین به اکانت شخصی شما را
از طریق مکالمه انجام می‌دهد: شماره تلفن → کد تایید → رمز دومرحله‌ای (در صورت نیاز).

⚠️ نکته‌ی امنیتی مهم: این ربات فقط به آیدی عددی تنظیم‌شده در ADMIN_TELEGRAM_ID
پاسخ می‌دهد. لینک این ربات را در اختیار هیچ‌کس دیگری قرار ندهید و کد ورودی
که تلگرام برایتان می‌فرستد را هرگز برای کس دیگری (حتی داخل همین ربات فرض کنید
کس دیگری باشد) ارسال نکنید.
"""

import logging
import re

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    PhoneNumberInvalidError,
    FloodWaitError,
    RPCError,
)

import db
import state
from config import API_ID, API_HASH, BOT_TOKEN, ADMIN_TELEGRAM_ID

logger = logging.getLogger(__name__)


def _only_admin(func):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.effective_user.id != ADMIN_TELEGRAM_ID:
            await update.effective_message.reply_text("این ربات خصوصی است و فقط برای مالک آن کار می‌کند.")
            return
        return await func(update, context)
    return wrapper


async def _cleanup_pending_client(admin_id):
    st = state.get_state(admin_id)
    if st and st.get("data", {}).get("client"):
        try:
            await st["data"]["client"].disconnect()
        except Exception:
            pass
    state.clear_state(admin_id)


def build_app(on_login_success):
    """on_login_success: تابع async که با session_string جدید صدا زده می‌شود
    تا سلف‌بات اصلی با آن (دوباره) راه‌اندازی شود."""

    application = Application.builder().token(BOT_TOKEN).build()

    @_only_admin
    async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        admin_id = update.effective_user.id
        await _cleanup_pending_client(admin_id)

        existing = db.get_setting("session_string", "")
        if existing:
            await update.effective_message.reply_text(
                "شما از قبل وارد اکانت شده‌اید و سلف‌بات فعال است.\n\n"
                "اگر می‌خواهید دوباره لاگین کنید (مثلاً اکانت دیگری)، دستور /relogin را بزنید.\n"
                "برای خروج از اکانت فعلی: /logout"
            )
            return

        client = TelegramClient(StringSession(), API_ID, API_HASH)
        await client.connect()
        state.set_state(admin_id, "await_phone", {"client": client})
        await update.effective_message.reply_text(
            "👋 برای فعال‌سازی سلف‌بات روی اکانتتان، شماره تلفن را با فرمت بین‌المللی بفرستید.\n\n"
            "مثال: +989123456789"
        )

    @_only_admin
    async def relogin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        admin_id = update.effective_user.id
        await _cleanup_pending_client(admin_id)
        client = TelegramClient(StringSession(), API_ID, API_HASH)
        await client.connect()
        state.set_state(admin_id, "await_phone", {"client": client})
        await update.effective_message.reply_text(
            "شماره تلفن اکانت جدید را با فرمت بین‌المللی بفرستید.\nمثال: +989123456789"
        )

    @_only_admin
    async def logout_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        admin_id = update.effective_user.id
        await _cleanup_pending_client(admin_id)
        db.set_setting("session_string", "")
        if application.bot_data.get("disconnect_userbot"):
            await application.bot_data["disconnect_userbot"]()
        await update.effective_message.reply_text(
            "🚪 از اکانت خارج شدید و سلف‌بات متوقف شد. برای ورود دوباره /start را بزنید."
        )

    @_only_admin
    async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        existing = db.get_setting("session_string", "")
        if existing:
            await update.effective_message.reply_text("✅ سلف‌بات فعال است و روی اکانت شما وصل است.")
        else:
            await update.effective_message.reply_text("❌ هنوز وارد هیچ اکانتی نشده‌اید. برای شروع /start را بزنید.")

    @_only_admin
    async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
        admin_id = update.effective_user.id
        st = state.get_state(admin_id)
        if not st:
            await update.effective_message.reply_text("برای شروع، دستور /start را بزنید.")
            return

        action = st["action"]
        data = st["data"]
        client = data.get("client")
        text = (update.message.text or "").strip()

        if action == "await_phone":
            phone = text
            try:
                sent = await client.send_code_request(phone)
            except PhoneNumberInvalidError:
                await update.effective_message.reply_text("❌ شماره نامعتبر است. دوباره با فرمت بین‌المللی بفرستید (مثال: +989123456789).")
                return
            except FloodWaitError as e:
                await update.effective_message.reply_text(
                    f"⏳ تلگرام موقتاً درخواست‌ها را محدود کرده است. تا پایان {e.seconds} ثانیه صبر کنید و درخواست را تکرار نکنید."
                )
                await _cleanup_pending_client(admin_id)
                return
            except RPCError as e:
                logger.warning("Telegram RPC error during send_code_request: %s", e)
                error_text = str(e).upper()
                if "RECAPTCHA_CHECK_SIGNUP" in error_text or (getattr(e, "code", None) == 403):
                    message = (
                        "تلگرام درخواست ورود این شماره را با بررسی امنیتی رد کرده است (403 / CAPTCHA).\n\n"
                        "این خطا از Railway یا قالب شماره به‌تنهایی قابل اثبات نیست و با تغییر +98 یا تکرار درخواست رفع نمی‌شود.\n"
                        "درخواست کد را فعلاً متوقف کنید و از اپ رسمی تلگرام برای ورود استفاده کنید. "
                        "این برنامه امکان حل یا دور زدن CAPTCHA تلگرام را ندارد."
                    )
                else:
                    message = f"تلگرام درخواست ورود را نپذیرفت (کد {getattr(e, 'code', 'نامشخص')}). بعداً از اپ رسمی بررسی کنید."
                await update.effective_message.reply_text(message)
                await _cleanup_pending_client(admin_id)
                return
            except Exception:
                logger.exception("send_code_request failed")
                await update.effective_message.reply_text(
                    "❌ هنگام درخواست کد خطای غیرمنتظره رخ داد. جزئیات فنی در لاگ Railway ثبت شده؛ فعلاً درخواست را تکرار نکنید."
                )
                await _cleanup_pending_client(admin_id)
                return

            state.set_state(admin_id, "await_code", {
                "client": client, "phone": phone, "phone_code_hash": sent.phone_code_hash,
            })
            await update.effective_message.reply_text(
                "📩 کدی که تلگرام برایتان فرستاده (پیامکی یا داخل خود اپ تلگرام) را ارسال کنید.\n\n"
                "⚠️ این کد را هرگز جای دیگری وارد نکنید یا برای کسی نفرستید، فقط همینجا."
            )
            return

        if action == "await_code":
            code = re.sub(r"\D", "", text)
            if not code:
                await update.effective_message.reply_text("لطفاً فقط کدی که دریافت کرده‌اید را بفرستید.")
                return
            phone = data["phone"]
            phone_code_hash = data["phone_code_hash"]
            try:
                await client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
            except SessionPasswordNeededError:
                state.set_state(admin_id, "await_password", {"client": client})
                await update.effective_message.reply_text(
                    "🔐 اکانت شما تایید دومرحله‌ای فعال دارد. رمز عبور (Cloud Password) را بفرستید."
                )
                return
            except (PhoneCodeInvalidError, PhoneCodeExpiredError):
                await update.effective_message.reply_text("❌ کد اشتباه یا منقضی‌شده است. دوباره با /start تلاش کنید.")
                await _cleanup_pending_client(admin_id)
                return
            except Exception as e:
                logger.exception("sign_in failed")
                await update.effective_message.reply_text(f"❌ خطا در ورود: {e}\nدوباره با /start تلاش کنید.")
                await _cleanup_pending_client(admin_id)
                return

            await _finish_login(update, admin_id, client, on_login_success)
            return

        if action == "await_password":
            password = text
            try:
                await client.sign_in(password=password)
            except Exception as e:
                logger.exception("2FA sign_in failed")
                await update.effective_message.reply_text(f"❌ رمز اشتباه است یا خطا رخ داد: {e}\nدوباره امتحان کنید.")
                return

            await _finish_login(update, admin_id, client, on_login_success)
            return

    async def _finish_login(update, admin_id, client, on_login_success):
        session_string = client.session.save()
        db.set_setting("session_string", session_string)
        state.clear_state(admin_id)
        await update.effective_message.reply_text("✅ با موفقیت وارد اکانت شدید! در حال فعال‌سازی سلف‌بات...")
        try:
            await on_login_success(session_string)
            await update.effective_message.reply_text("🎉 سلف‌بات با موفقیت روی اکانت شما فعال شد.")
        except Exception as e:
            logger.exception("starting userbot after login failed")
            await update.effective_message.reply_text(f"⚠️ لاگین موفق بود اما راه‌اندازی سلف‌بات با خطا مواجه شد: {e}")

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("relogin", relogin_command))
    application.add_handler(CommandHandler("logout", logout_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_router))

    return application
