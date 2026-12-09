import os
import json
import base64
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from google import genai
from google.genai import types as genai_types

# خواندن کلیدها از Secrets گیت‌هاب
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
client = genai.Client(api_key=GEMINI_API_KEY)

# حافظه موقت برای نگهداری تحلیل‌های در انتظار تایید
pending_analyses = {}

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

def build_mermaid_url(data: dict) -> str:
    """تبدیل ساختار JSON تری‌پاد بتا به لینک تصویر نمودار درختی"""
    tree = data.get("core_tree", {})
    hazard = tree.get("hazard", "عامل خطر").replace('"', "'")
    event = tree.get("top_event", "رویداد اصلی").replace('"', "'")
    target = tree.get("target", "هدف").replace('"', "'")
    consequence = tree.get("consequence", "پیامد").replace('"', "'")

    lines = [
        "graph LR",
        f'    H["⚠️ عامل خطر:<br/>{hazard}"] --> E["💥 رویداد اصلی:<br/>{event}"]',
        f'    T["🎯 هدف:<br/>{target}"] --> E',
        f'    E --> C["📉 پیامد:<br/>{consequence}"]'
    ]

    for i, b in enumerate(data.get("barriers", []), 1):
        b_name = b.get("barrier_name", "مانع").replace('"', "'")
        b_status = b.get("status", "")
        brf = b.get("triad", {}).get("brf_code", "")
        sop = b.get("sop_reference", "")
        lines.append(f'    B{i}["🛡 {b_name}<br/>({b_status} | {sop} - {brf})"] -.-> E')

    mermaid_code = "\n".join(lines)
    encoded = base64.urlsafe_b64encode(mermaid_code.encode("utf-8")).decode("utf-8")
    return f"https://mermaid.ink/img/{encoded}?bgColor=white"

def get_approval_keyboard(analysis_id: str) -> InlineKeyboardMarkup:
    """ایجاد دکمه‌های گیت تایید انسانی"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ تایید نهایی گزارش", callback_data=f"approve:{analysis_id}"),
            InlineKeyboardButton(text="✏️ نیاز به اصلاح", callback_data=f"reject:{analysis_id}")
        ]
    ])

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "سلام! دستیار هوشمند تحلیل حوادث HSE ساغند آماده است.\n"
        "شرح حادثه یا شبه‌حادثه را ارسال کنید تا نمودار درختی تری‌پاد بتا و گزارش آن تولید شود."
    )

@dp.message()
async def analyze_incident(message: types.Message):
    if not message.text:
        return

    wait_msg = await message.answer("⏳ در حال تحلیل حادثه و رسم نمودار تری‌پاد بتا...")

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
        chart_url = build_mermaid_url(data)
