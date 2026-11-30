from __future__ import annotations

import logging
import os
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from bot_core import load_bank, search_bank

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("baccalaurea-plus")

BASE_DIR = Path(__file__).resolve().parent
BANK_PATH = Path(os.getenv("BANK_PATH", str(BASE_DIR / "bank_questions_answers.json")))
BANK = load_bank(BANK_PATH)

WELCOME = (
    "السلام عليكم ورحمة الله وبركاته\n"
    "مرحبًا بك في بكالوريا بلس 📚\n\n"
    "ابعت نص السؤال، وهبحث عنه في بنك الأسئلة وأعرض أقرب إجابة محفوظة.\n"
    "الأوامر: /start /help /stats /search"
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(WELCOME)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "ابعت نص السؤال كما يظهر في المصدر.\n\n"
            "/search متبوعًا بنص السؤال للبحث.\n"
            "/stats لعرض عدد الأسئلة.\n\n"
            "تنبيه: البوت يبحث في البنك المحفوظ فقط، ولا يتصل بمنصة SPRIX "
            "ولا يختار الإجابات داخلها."
        )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        levels = len({x.get("level_id") for x in BANK if x.get("level_id")})
        await update.message.reply_text(
            f"عدد الأسئلة المحمّلة: {len(BANK)}\n"
            f"عدد رموز المستويات المسجلة في الملف: {levels}"
        )


async def answer_query(
    update: Update, context: ContextTypes.DEFAULT_TYPE, query: str
) -> None:
    if not update.message:
        return
    if not query.strip():
        await update.message.reply_text("ابعت نص السؤال بعد الأمر أو في رسالة عادية.")
        return

    matches = search_bank(query, BANK, 3)
    if not matches:
        await update.message.reply_text("البنك لا يحتوي على نتائج قابلة للبحث حاليًا.")
        return

    best_score, best = matches[0]
    if best_score >= 0.84:
        prefix = "تطابق قوي" if best_score >= 0.94 else "أقرب تطابق"
        msg = (
            f"✅ {prefix} ({best_score:.0%})\n\n"
            f"السؤال:\n{best['question']}\n\n"
            f"الإجابة المسجلة:\n{best['answer']}\n\n"
            f"المصدر: {best.get('level_title', '')} — {best.get('lesson', '')}\n\n"
            "راجع نص السؤال قبل اعتماد الإجابة؛ المطابقة الآلية قد تخطئ."
        )
        await update.message.reply_text(msg)
    elif best_score >= 0.48:
        lines = ["لم أجد تطابقًا كافيًا. دي أقرب نتائج للمراجعة:"]
        for i, (score, row) in enumerate(matches, 1):
            lines.append(
                f"\n{i}) {score:.0%}\nالسؤال: {row['question']}\n"
                f"الإجابة: {row['answer']}"
            )
        await update.message.reply_text("\n".join(lines))
    else:
        await update.message.reply_text(
            "ملقتش سؤال قريب في البنك. جرّب تبعت نص السؤال كاملًا كما هو."
        )


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await answer_query(update, context, update.message.text or "")


async def search_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await answer_query(update, context, " ".join(context.args))


def build_application() -> Application:
    app = Application.builder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("search", search_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))
    return app


def main() -> None:
    if not os.getenv("TELEGRAM_BOT_TOKEN"):
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing from environment secrets.")

    app = build_application()
    mode = os.getenv("MODE", "polling").strip().lower()
    log.info("Loaded %s questions. Starting in %s mode.", len(BANK), mode)

    if mode == "webhook":
        base_url = os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL")
        secret = os.getenv("WEBHOOK_SECRET")
        if not base_url:
            raise RuntimeError("Set WEBHOOK_URL or use a host that provides RENDER_EXTERNAL_URL.")
        if not secret:
            raise RuntimeError("Set WEBHOOK_SECRET as a private environment secret.")
        base_url = base_url.rstrip("/")
        app.run_webhook(
            listen="0.0.0.0",
            port=int(os.getenv("PORT", "10000")),
            url_path="telegram",
            webhook_url=f"{base_url}/telegram",
            secret_token=secret,
            bootstrap_retries=-1,
            drop_pending_updates=False,
        )
    elif mode == "polling":
        app.run_polling(drop_pending_updates=False, bootstrap_retries=-1)
    else:
        raise RuntimeError("MODE must be either 'polling' or 'webhook'.")


if __name__ == "__main__":
    main()
