import os
import json
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from google import genai
from google.genai import types as genai_types

# خواندن کلیدها از Secrets گیت‌هاب
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
client = genai.Client(api_key=GEMINI_API_KEY)

# قوانین و دستورالعمل‌های اجرایی مجتمع معدنی ساغند
SYSTEM_INSTRUCTION = """
تو یک کارشناس ارشد و متخصص HSE در مجتمع معدنی ساغند هستی.
وظیفه تو تحلیل حوادث و شبه‌حوادث ارسالی کاربران بر اساس روش استاندارد Tripod Beta و ۱۰ دستورالعمل داخلی ساغند (SOP-01 تا SOP-10) و ۱۱ عامل پایه ریسک (DE, HW, MM, HK, EC, PR, TR, CO, IG, OR, DF) است.

خروجی را دقیقاً در قالب JSON استاندارد زیر برگردان:
{
  "incident_summary": "خلاصه مهندسی حادثه",
  "core_tree": {
    "hazard": "عامل خطر",
    "top_event": "رویداد اصلی",
    "target": "هدف آسیب‌دیده",
    "consequence": "پیامد نهایی"
  },
  "barriers": [
    {
      "barrier_name": "نام مانع شکست‌خورده یا ناموجود",
      "status": "Failed | Missing | Inadequate",
      "sop_reference": "کد دستورالعمل مرتبط (مثلاً SOP-01)",
      "triad": {
        "immediate_cause": "علت فوری",
        "precondition": "پیش‌شرط",
        "underlying_cause": "علت ریشه‌ای سازمانی",
        "brf_code": "کد دوحرفی BRF"
      },
      "corrective_action": "اقدام اصلاحی پیشنهادی"
    }
  ]
}
"""

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "سلام! من دستیار هوشمند تحلیل حوادث HSE ساغند هستم.\n"
        "شرح حادثه یا شبه‌حادثه را بفرستید تا تحلیل تری‌پاد بتا را انجام دهم."
    )

@dp.message()
async def analyze_incident(message: types.Message):
    if not message.text:
        return

    wait_msg = await message.answer("⏳ در حال تحلیل حادثه بر اساس دستورالعمل‌های ساغند...")

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=message.text,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                temperature=0.2
            )
        )

        data = json.loads(response.text)
        tree = data.get("core_tree", {})

        # فرمت‌بندی خوانا برای نمایش در تلگرام
        report = (
            f"📋 گزارش تحلیل حادثه (Tripod Beta)\n\n"
            f"🔸 خلاصه: {data.get('incident_summary', '-')}\n\n"
            f"⚠️ عامل خطر (Hazard): {tree.get('hazard', '-')}\n"
            f"💥 رویداد اصلی (Top Event): {tree.get('top_event', '-')}\n"
            f"🎯 هدف (Target): {tree.get('target', '-')}\n"
            f"📉 پیامد: {tree.get('consequence', '-')}\n\n"
            f"🛡 موانع شکست‌خورده و ریشه‌یابی:\n"
        )

        for i, b in enumerate(data.get("barriers", []), 1):
            triad = b.get("triad", {})
            report += (
                f"\n{i}. {b.get('barrier_name')} ({b.get('status')})\n"
                f"   • دستورالعمل: {b.get('sop_reference')} | کد BRF: {triad.get('brf_code')}\n"
                f"   • علت فوری: {triad.get('immediate_cause')}\n"
                f"   • پیش‌شرط: {triad.get('precondition')}\n"
                f"   • علت ریشه‌ای: {triad.get('underlying_cause')}\n"
                f"   • اقدام اصلاحی: {b.get('corrective_action')}\n"
            )

        await wait_msg.edit_text(report, parse_mode="Markdown")

    except Exception as e:
        await wait_msg.edit_text(f"❌ خطا در تحلیل:\n{str(e)}", parse_mode="Markdown")

async def main():
    await dp.start_polling(bot)

if name == "__main__":
    asyncio.run(main())
