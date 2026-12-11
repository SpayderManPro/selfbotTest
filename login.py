# -*- coding: utf-8 -*-
"""
این اسکریپت را فقط *یک‌بار* و روی سیستم خودتان (نه روی Railway) اجرا کنید.

کاری که انجام می‌دهد:
1. از شما API_ID و API_HASH را می‌پرسد (از my.telegram.org گرفته می‌شود).
2. شماره تلفن اکانتی که می‌خواهید ربات رویش فعال شود را می‌پرسد.
3. کدی که تلگرام برایتان می‌فرستد (پیامک یا داخل خود اپ تلگرام) را می‌پرسد.
4. اگر تایید دومرحله‌ای (رمز عبور Cloud Password) فعال باشد، آن را هم می‌پرسد.
5. در پایان یک "Session String" چاپ می‌کند.

این رشته را کپی کنید و در پروژه‌ی Railway، در بخش Variables، با نام SESSION_STRING
قرار دهید. از این به بعد نیازی به تکرار این مراحل نیست؛ ربات با همین رشته وارد
اکانت شما می‌شود.

⚠️ این رشته دقیقاً معادل رمز عبور اکانت تلگرام شماست. آن را برای هیچ‌کس ارسال
نکنید و در جایی عمومی (مثل گیت‌هاب پابلیک) قرار ندهید.

نحوه‌ی اجرا:
    pip install telethon
    python login.py
"""

from telethon import TelegramClient
from telethon.sessions import StringSession


def main():
    print("=" * 60)
    print("ورود به اکانت تلگرام برای ساخت Session String")
    print("=" * 60)

    api_id = input("API_ID را وارد کنید (از my.telegram.org): ").strip()
    api_hash = input("API_HASH را وارد کنید (از my.telegram.org): ").strip()

    try:
        api_id = int(api_id)
    except ValueError:
        print("❌ API_ID باید عدد باشد.")
        return

    with TelegramClient(StringSession(), api_id, api_hash) as client:
        session_string = client.session.save()
        me = client.get_me()
        print("\n✅ با موفقیت وارد شدید!")
        print(f"نام اکانت: {me.first_name or ''} {me.last_name or ''}".strip())
        print(f"یوزرنیم: @{me.username}" if me.username else "یوزرنیم: ندارد")
        print(f"آیدی عددی: {me.id}")
        print("\n" + "=" * 60)
        print("این رشته را کپی کنید و در Railway با نام SESSION_STRING قرار دهید:")
        print("=" * 60)
        print(session_string)
        print("=" * 60)

        with open("session_string.txt", "w", encoding="utf-8") as f:
            f.write(session_string)
        print("\nاین مقدار همچنین در فایل session_string.txt هم ذخیره شد.")
        print("⚠️ این فایل را حتماً پاک کنید یا جای امنی نگه دارید و آن را آپلود نکنید.")


if __name__ == "__main__":
    main()
