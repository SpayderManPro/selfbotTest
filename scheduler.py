# -*- coding: utf-8 -*-
"""
تسک پس‌زمینه‌ای که هر دقیقه چک می‌کند و طبق فاصله‌ی زمانی تنظیم‌شده،
تبلیغ را در گروه‌های فعال ارسال (فوروارد) می‌کند.
"""

import asyncio
import logging
import time

import db

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 60


async def run(client):
    logger.info("زمان‌بند ارسال تبلیغ شروع شد.")
    while True:
        try:
            await _tick(client)
        except Exception:
            logger.exception("خطا در زمان‌بند ارسال تبلیغ")
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)


async def _tick(client):
    now = int(time.time())
    for group in db.get_enabled_ad_groups():
        last_sent = group["last_sent_at"]
        interval_seconds = group["interval_minutes"] * 60
        if last_sent is not None and (now - last_sent) < interval_seconds:
            continue
        try:
            await client.forward_messages(
                entity=group["chat_id"],
                messages=group["source_msg_id"],
                from_peer=group["source_chat_id"],
            )
            db.update_ad_group_last_sent(group["chat_id"], now)
            logger.info("تبلیغ به گروه %s ارسال شد.", group["chat_id"])
        except Exception:
            logger.exception("ارسال تبلیغ به گروه %s ناموفق بود", group["chat_id"])
