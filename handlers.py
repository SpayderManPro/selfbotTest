# -*- coding: utf-8 -*-
"""
تمام منطق دستورات، منشی (ساده و پیشرفته) و آنتی‌گروه در این فایل است.
"""

import logging
import time

from telethon import events

import db
import state

logger = logging.getLogger(__name__)

START_TIME = time.time()


# ---------------------------------------------------------------------------
# مجموعه‌ی کلیدواژه‌های هر دستور (انگلیسی | فارسی)
# ---------------------------------------------------------------------------

TRIGGERS = {
    "stats": {"stats", "وضعیت"},
    "ping": {"ping", "پینگ"},
    "groups_list": {"groups list", "لیست گروه ها", "لیست گروه‌ها"},
    "bot_phone": {"bot phone", "شماره ربات"},
    "id": {"id", "ایدی", "آیدی"},

    "adgroup_on": {"adgroup on", "تبلیغ در گروه روشن", "تبلیغ گروه روشن"},
    "adgroup_off": {"adgroup off", "تبلیغ در گروه خاموش", "تبلیغ گروه خاموش"},
    "set_ad_group": {"set ad group", "تنظیم تبلیغ گروه"},
    "set_ad_time_group": {"set ad time group", "تنظیم زمان ارسال به گروه", "تنظیم زمان تبلیغ گروه"},

    "add_admin": {"add admin", "افزودن ادمین"},
    "remove_admin": {"remove admin", "حذف ادمین"},

    "set_secretary": {"set secretary", "تنظیم منشی"},
    "secretary_on": {"secretary on", "منشی روشن"},
    "secretary_off": {"secretary off", "منشی خاموش"},
    "secretary_show": {"secretary show", "منشی نمایش", "نمایش منشی"},
    "secretary_clear": {"secretary clear", "حذف منشی"},

    "adv_secretary_on": {"advanced secretary on", "منشی پیشرفته روشن"},
    "adv_secretary_off": {"advanced secretary off", "منشی پیشرفته خاموش"},
    "set_question": {"set question", "تنظیم سوال"},
    "set_answer": {"set answer", "تنظیم پاسخ"},
    "advanced_list": {"advanced list", "لیست منشی پیشرفته"},
    "advanced_clear": {"advanced clear", "حذف منشی پیشرفته"},

    "mute": {"mute", "سکوت"},
    "unmute": {"unmute", "حذف سکوت"},
    "mute_list": {"mute list", "لیست سکوت"},
    "mute_clear": {"mute clear", "پاکسازی سکوت"},

    "anti_group_on": {"anti group", "آنتی گروه"},
    "anti_group_off": {"anti group off", "حذف آنتی گروه"},
    "anti_group_list": {"anti group list", "لیست آنتی گروه"},
}


def _match(text, key):
    return text.strip().lower() in {t.lower() for t in TRIGGERS[key]}


async def send_result(event, text):
    """اگر پیام از طرف خود مالک اکانت بود، همان پیام را ادیت می‌کند (تمیزتر)،
    وگرنه (ادمین دیگر) به‌صورت ریپلای پاسخ می‌دهد."""
    if event.out:
        try:
            await event.edit(text)
            return
        except Exception:
            pass
    try:
        await event.reply(text)
    except Exception:
        logger.exception("could not send result")


async def setup(client):
    me = await client.get_me()
    OWNER_ID = me.id
    OWNER_PHONE = me.phone
    db.set_setting("owner_id", str(OWNER_ID))

    def is_authorized(event):
        if event.out:
            return True
        return event.sender_id == OWNER_ID or db.is_extra_admin(event.sender_id)

    def is_privileged_sender(sender_id):
        return sender_id == OWNER_ID or db.is_extra_admin(sender_id)

    # -----------------------------------------------------------------
    # دستورات ساده (بدون نیاز به ریپلای)
    # -----------------------------------------------------------------

    async def cmd_stats(event):
        ad_groups = db.get_all_ad_groups()
        enabled_ads = [g for g in ad_groups if g["enabled"]]
        secretary_on = db.get_setting("secretary_enabled", "0") == "1"
        adv_on = db.get_setting("advanced_secretary_enabled", "0") == "1"
        uptime_sec = int(time.time() - START_TIME)
        hours, rem = divmod(uptime_sec, 3600)
        minutes, seconds = divmod(rem, 60)
        text = (
            "📊 وضعیت ربات\n\n"
            f"⏱ زمان فعالیت: {hours}h {minutes}m {seconds}s\n"
            f"👥 تعداد ادمین‌های اضافه: {len(db.list_admins())}\n"
            f"📢 گروه‌های تبلیغ‌شده: {len(ad_groups)} (فعال: {len(enabled_ads)})\n"
            f"🗒 منشی ساده: {'روشن ✅' if secretary_on else 'خاموش ❌'}\n"
            f"🧠 منشی پیشرفته: {'روشن ✅' if adv_on else 'خاموش ❌'}\n"
            f"📚 تعداد پرسش/پاسخ‌ها: {len(db.list_qa())}\n"
            f"🔇 تعداد کاربران سکوت: {len(db.list_mute())}\n"
            f"🛡 گروه‌های تحت آنتی‌گروه: {len(db.list_antigroup())}"
        )
        await send_result(event, text)

    async def cmd_ping(event):
        start = time.time()
        if event.out:
            await event.edit("🏓 در حال بررسی...")
            elapsed = (time.time() - start) * 1000
            await event.edit(f"🏓 Pong!\n{elapsed:.0f}ms")
        else:
            msg = await event.reply("🏓 در حال بررسی...")
            elapsed = (time.time() - start) * 1000
            await msg.edit(f"🏓 Pong!\n{elapsed:.0f}ms")

    async def cmd_groups_list(event):
        lines = []
        async for dialog in client.iter_dialogs():
            if dialog.is_group or (dialog.is_channel and getattr(dialog.entity, "megagroup", False)):
                lines.append(f"• {dialog.name} | {dialog.id}")
        if not lines:
            text = "شما عضو هیچ گروهی نیستید."
        else:
            text = "📋 لیست گروه‌ها:\n\n" + "\n".join(lines[:80])
            if len(lines) > 80:
                text += f"\n\n... و {len(lines) - 80} گروه دیگر"
        await send_result(event, text)

    async def cmd_bot_phone(event):
        phone = f"+{OWNER_PHONE}" if OWNER_PHONE else "نامشخص (مخفی شده)"
        await send_result(event, f"📱 شماره اکانت: {phone}")

    async def cmd_id(event):
        reply_msg = await event.get_reply_message()
        if reply_msg:
            sender = await reply_msg.get_sender()
            uname = f"@{sender.username}" if getattr(sender, "username", None) else "ندارد"
            text = f"👤 آیدی عددی: {sender.id}\nیوزرنیم: {uname}"
        else:
            sender = await event.get_sender()
            uname = f"@{sender.username}" if getattr(sender, "username", None) else "ندارد"
            text = f"👤 آیدی عددی شما: {sender.id}\nیوزرنیم: {uname}"
        await send_result(event, text)

    # -----------------------------------------------------------------
    # تبلیغ در گروه
    # -----------------------------------------------------------------

    async def cmd_adgroup_on(event):
        chat_id = event.chat_id
        ag = db.get_ad_group(chat_id)
        if not ag or not ag["source_msg_id"]:
            await send_result(
                event,
                "❌ ابتدا با دستور «تنظیم تبلیغ گروه» (به‌صورت ریپلای روی پیام تبلیغ) محتوا را تنظیم کنید.",
            )
            return
        db.set_ad_group_enabled(chat_id, True)
        await send_result(event, f"✅ ارسال خودکار تبلیغ در این گروه فعال شد.\n(هر {ag['interval_minutes']} دقیقه یک‌بار)")

    async def cmd_adgroup_off(event):
        chat_id = event.chat_id
        db.set_ad_group_enabled(chat_id, False)
        await send_result(event, "⛔️ ارسال خودکار تبلیغ در این گروه غیرفعال شد.")

    async def cmd_set_ad_group(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg:
            await send_result(event, "❌ این دستور را باید روی پیامی که می‌خواهید تبلیغ شود، ریپلای کنید.")
            return
        chat = await event.get_chat()
        chat_title = getattr(chat, "title", None) or "بدون‌نام"
        db.upsert_ad_group_source(event.chat_id, chat_title, reply_msg.chat_id, reply_msg.id)
        await send_result(
            event,
            "✅ محتوای تبلیغ این گروه ذخیره شد.\n\n"
            "برای فعال کردن ارسال خودکار: «تبلیغ در گروه روشن»\n"
            "برای تنظیم فاصله‌ی زمانی: «تنظیم زمان ارسال به گروه»",
        )

    async def cmd_set_ad_time_group(event):
        chat_id = event.chat_id
        ag = db.get_ad_group(chat_id)
        if not ag or not ag["source_msg_id"]:
            await send_result(event, "❌ ابتدا با دستور «تنظیم تبلیغ گروه» محتوای تبلیغ را مشخص کنید.")
            return
        state.set_state(event.sender_id, "await_ad_time", {"chat_id": chat_id})
        await send_result(event, "⏱ هر چند دقیقه یک‌بار ارسال شود؟ فقط عدد بفرستید (مثال: 60)")

    async def handle_await_ad_time(event, st):
        text = (event.raw_text or "").strip()
        if not text.isdigit() or int(text) < 1:
            await event.reply("❌ لطفاً فقط یک عدد صحیح و بزرگ‌تر از صفر ارسال کنید (تعداد دقیقه).")
            return
        minutes = int(text)
        chat_id = st["data"]["chat_id"]
        db.set_ad_group_interval(chat_id, minutes)
        state.clear_state(event.sender_id)
        await send_result(event, f"✅ فاصله‌ی زمانی ارسال تبلیغ این گروه روی {minutes} دقیقه تنظیم شد.")

    # -----------------------------------------------------------------
    # مدیریت ادمین
    # -----------------------------------------------------------------

    async def cmd_add_admin(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg:
            await send_result(event, "❌ این دستور را روی پیام کاربری که می‌خواهید ادمین کنید، ریپلای کنید.")
            return
        target = await reply_msg.get_sender()
        db.add_admin(target.id)
        uname = f"@{target.username}" if getattr(target, "username", None) else target.id
        await send_result(event, f"✅ {uname} به‌عنوان ادمین ربات اضافه شد.")

    async def cmd_remove_admin(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg:
            await send_result(event, "❌ این دستور را روی پیام کاربری که می‌خواهید حذف کنید، ریپلای کنید.")
            return
        target = await reply_msg.get_sender()
        db.remove_admin(target.id)
        uname = f"@{target.username}" if getattr(target, "username", None) else target.id
        await send_result(event, f"✅ {uname} از لیست ادمین‌های ربات حذف شد.")

    # -----------------------------------------------------------------
    # منشی ساده
    # -----------------------------------------------------------------

    async def cmd_set_secretary(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg or not (reply_msg.raw_text or "").strip():
            await send_result(event, "❌ این دستور را روی یک پیام متنی (متن پاسخ خودکار) ریپلای کنید.")
            return
        db.set_setting("secretary_text", reply_msg.raw_text.strip())
        await send_result(event, "✅ متن منشی ذخیره شد.\nبرای فعال‌سازی: «منشی روشن»")

    async def cmd_secretary_on(event):
        text = db.get_setting("secretary_text", "")
        if not text:
            await send_result(event, "❌ ابتدا با «تنظیم منشی» (ریپلای روی متن) یک پیام تنظیم کنید.")
            return
        db.set_setting("secretary_enabled", "1")
        await send_result(event, "✅ منشی ساده فعال شد.")

    async def cmd_secretary_off(event):
        db.set_setting("secretary_enabled", "0")
        await send_result(event, "⛔️ منشی ساده غیرفعال شد.")

    async def cmd_secretary_show(event):
        enabled = db.get_setting("secretary_enabled", "0") == "1"
        text = db.get_setting("secretary_text", "")
        result = f"وضعیت: {'روشن ✅' if enabled else 'خاموش ❌'}\n\nمتن فعلی:\n{text or 'تنظیم نشده'}"
        await send_result(event, result)

    async def cmd_secretary_clear(event):
        db.set_setting("secretary_text", "")
        db.set_setting("secretary_enabled", "0")
        await send_result(event, "🗑 متن منشی پاک شد و منشی غیرفعال شد.")

    # -----------------------------------------------------------------
    # منشی پیشرفته
    # -----------------------------------------------------------------

    async def cmd_adv_secretary_on(event):
        db.set_setting("advanced_secretary_enabled", "1")
        await send_result(event, "✅ منشی پیشرفته فعال شد.")

    async def cmd_adv_secretary_off(event):
        db.set_setting("advanced_secretary_enabled", "0")
        await send_result(event, "⛔️ منشی پیشرفته غیرفعال شد.")

    async def cmd_set_question(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg or not (reply_msg.raw_text or "").strip():
            await send_result(event, "❌ این دستور را روی پیام متنی سوال ریپلای کنید.")
            return
        state.set_state(event.sender_id, "pending_qa_question", {"question": reply_msg.raw_text.strip()})
        await send_result(event, "✅ سوال ذخیره شد. حالا با دستور «تنظیم پاسخ» روی متن پاسخ ریپلای کنید.")

    async def cmd_set_answer(event):
        st = state.get_state(event.sender_id)
        if not st or st.get("action") != "pending_qa_question":
            await send_result(event, "❌ ابتدا با «تنظیم سوال» یک سوال مشخص کنید.")
            return
        reply_msg = await event.get_reply_message()
        if not reply_msg or not (reply_msg.raw_text or "").strip():
            await send_result(event, "❌ این دستور را روی پیام متنی پاسخ ریپلای کنید.")
            return
        question = st["data"]["question"]
        answer = reply_msg.raw_text.strip()
        db.add_qa(question, answer)
        state.clear_state(event.sender_id)
        await send_result(event, f"✅ ذخیره شد:\nسوال: {question}\nپاسخ: {answer}")

    async def cmd_advanced_list(event):
        qa_list = db.list_qa()
        if not qa_list:
            await send_result(event, "لیست منشی پیشرفته خالی است.")
            return
        lines = [f"{i+1}. {qa['question']} ← {qa['answer']}" for i, qa in enumerate(qa_list)]
        await send_result(event, "📚 لیست منشی پیشرفته:\n\n" + "\n".join(lines))

    async def cmd_advanced_clear(event):
        reply_msg = await event.get_reply_message()
        if reply_msg and (reply_msg.raw_text or "").strip():
            deleted = db.delete_qa_by_question(reply_msg.raw_text.strip())
            if deleted:
                await send_result(event, "🗑 این مورد از منشی پیشرفته حذف شد.")
            else:
                await send_result(event, "این متن در لیست منشی پیشرفته پیدا نشد.")
        else:
            db.clear_qa()
            await send_result(event, "🗑 تمام موارد منشی پیشرفته پاک شد.")

    # -----------------------------------------------------------------
    # سکوت
    # -----------------------------------------------------------------

    async def cmd_mute(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg:
            await send_result(event, "❌ این دستور را روی پیام کاربر موردنظر ریپلای کنید.")
            return
        target = await reply_msg.get_sender()
        db.add_mute(target.id)
        await send_result(event, f"🔇 این کاربر ({target.id}) سکوت شد؛ منشی دیگر برایش پاسخ خودکار نمی‌فرستد.")

    async def cmd_unmute(event):
        reply_msg = await event.get_reply_message()
        if not reply_msg:
            await send_result(event, "❌ این دستور را روی پیام کاربر موردنظر ریپلای کنید.")
            return
        target = await reply_msg.get_sender()
        db.remove_mute(target.id)
        await send_result(event, f"🔊 سکوت این کاربر ({target.id}) برداشته شد.")

    async def cmd_mute_list(event):
        ids = db.list_mute()
        if not ids:
            await send_result(event, "لیست سکوت خالی است.")
            return
        await send_result(event, "🔇 لیست سکوت:\n\n" + "\n".join(str(i) for i in ids))

    async def cmd_mute_clear(event):
        db.clear_mute()
        await send_result(event, "🗑 لیست سکوت پاکسازی شد.")

    # -----------------------------------------------------------------
    # آنتی گروه
    # -----------------------------------------------------------------

    async def cmd_anti_group_on(event):
        if not event.is_group:
            await send_result(event, "❌ این دستور را داخل خود گروه اجرا کنید.")
            return
        chat = await event.get_chat()
        db.set_antigroup(event.chat_id, getattr(chat, "title", "") or "", True)
        await send_result(event, "🛡 آنتی‌گروه برای این گروه فعال شد (حذف خودکار پیام‌های حاوی لینک/اسپم از اعضای غیرادمین).")

    async def cmd_anti_group_off(event):
        db.remove_antigroup(event.chat_id)
        await send_result(event, "⛔️ آنتی‌گروه برای این گروه غیرفعال شد.")

    async def cmd_anti_group_list(event):
        rows = db.list_antigroup()
        if not rows:
            await send_result(event, "هیچ گروهی تحت آنتی‌گروه نیست.")
            return
        lines = [f"• {r['chat_title'] or 'بدون‌نام'} | {r['chat_id']}" for r in rows]
        await send_result(event, "🛡 گروه‌های تحت آنتی‌گروه:\n\n" + "\n".join(lines))

    # -----------------------------------------------------------------
    # دیسپچر دستورات
    # -----------------------------------------------------------------

    COMMAND_HANDLERS = {
        "stats": cmd_stats,
        "ping": cmd_ping,
        "groups_list": cmd_groups_list,
        "bot_phone": cmd_bot_phone,
        "id": cmd_id,
        "adgroup_on": cmd_adgroup_on,
        "adgroup_off": cmd_adgroup_off,
        "set_ad_group": cmd_set_ad_group,
        "set_ad_time_group": cmd_set_ad_time_group,
        "add_admin": cmd_add_admin,
        "remove_admin": cmd_remove_admin,
        "set_secretary": cmd_set_secretary,
        "secretary_on": cmd_secretary_on,
        "secretary_off": cmd_secretary_off,
        "secretary_show": cmd_secretary_show,
        "secretary_clear": cmd_secretary_clear,
        "adv_secretary_on": cmd_adv_secretary_on,
        "adv_secretary_off": cmd_adv_secretary_off,
        "set_question": cmd_set_question,
        "set_answer": cmd_set_answer,
        "advanced_list": cmd_advanced_list,
        "advanced_clear": cmd_advanced_clear,
        "mute": cmd_mute,
        "unmute": cmd_unmute,
        "mute_list": cmd_mute_list,
        "mute_clear": cmd_mute_clear,
        "anti_group_on": cmd_anti_group_on,
        "anti_group_off": cmd_anti_group_off,
        "anti_group_list": cmd_anti_group_list,
    }

    async def try_handle_command(event, text):
        for key, handler in COMMAND_HANDLERS.items():
            if _match(text, key):
                await handler(event)
                return True
        return False

    # -----------------------------------------------------------------
    # منشی (پاسخ خودکار به پیام‌های خصوصی دیگران)
    # -----------------------------------------------------------------

    async def maybe_secretary_reply(event, sender_id, text):
        if is_privileged_sender(sender_id):
            return
        if db.is_muted(sender_id):
            return

        adv_enabled = db.get_setting("advanced_secretary_enabled", "0") == "1"
        if adv_enabled and text:
            answer = db.find_qa_answer(text)
            if answer:
                try:
                    await event.reply(answer)
                except Exception:
                    logger.exception("secretary advanced reply failed")
                return

        simple_enabled = db.get_setting("secretary_enabled", "0") == "1"
        sec_text = db.get_setting("secretary_text", "")
        if simple_enabled and sec_text and state.can_send_secretary_reply(sender_id):
            try:
                await event.reply(sec_text)
                state.mark_secretary_replied(sender_id)
            except Exception:
                logger.exception("secretary simple reply failed")

    # -----------------------------------------------------------------
    # آنتی‌گروه (بررسی پیام‌های دیگران داخل گروه‌های محافظت‌شده)
    # -----------------------------------------------------------------

    async def maybe_antigroup_check(event, sender_id, text):
        if is_privileged_sender(sender_id):
            return
        if not db.is_antigroup_enabled(event.chat_id):
            return
        if not text:
            return
        lower = text.lower()
        suspicious = (
            "t.me/" in lower
            or "telegram.me/" in lower
            or lower.startswith("http://")
            or lower.startswith("https://")
            or text.count("@") >= 3
        )
        if suspicious:
            try:
                await event.delete()
                logger.info("anti-group: deleted suspicious message in %s", event.chat_id)
            except Exception:
                logger.info("anti-group: no permission to delete in %s", event.chat_id)

    # -----------------------------------------------------------------
    # هندلر اصلی
    # -----------------------------------------------------------------

    @client.on(events.NewMessage())
    async def dispatcher(event):
        try:
            sender_id = event.sender_id
            text = (event.raw_text or "").strip()
            authorized = event.out or sender_id == OWNER_ID or db.is_extra_admin(sender_id)

            if authorized:
                st = state.get_state(sender_id)
                if st and st.get("action") == "await_ad_time" and text:
                    await handle_await_ad_time(event, st)
                    return

                if text:
                    handled = await try_handle_command(event, text)
                    if handled:
                        return

            if not event.out and event.is_private:
                await maybe_secretary_reply(event, sender_id, text)
                return

            if not event.out and event.is_group:
                await maybe_antigroup_check(event, sender_id, text)
                return

        except Exception:
            logger.exception("خطا در پردازش پیام")

    logger.info("تمام هندلرها ثبت شدند.")
