import asyncio
import logging
import os
from collections import defaultdict, deque

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionSender
from dotenv import load_dotenv
from groq import AsyncGroq

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "Ты полезный, дружелюбный ассистент. Отвечай на языке пользователя. Если не знаешь — скажи прямо.",
)
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "12"))

if not TELEGRAM_BOT_TOKEN or not GROQ_API_KEY:
    raise RuntimeError("Заполните TELEGRAM_BOT_TOKEN и GROQ_API_KEY в файле .env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()
groq = AsyncGroq(api_key=GROQ_API_KEY)
# In-memory conversation history; it resets when the process restarts.
histories: dict[int, deque] = defaultdict(lambda: deque(maxlen=MAX_HISTORY_MESSAGES))


def telegram_chunks(text: str, limit: int = 4000) -> list[str]:
    """Split long model responses into Telegram-safe messages."""
    chunks = []
    while len(text) > limit:
        split_at = text.rfind("\n", 0, limit)
        if split_at < limit // 2:
            split_at = text.rfind(" ", 0, limit)
        if split_at < limit // 2:
            split_at = limit
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()
    if text:
        chunks.append(text)
    return chunks or ["Не удалось получить ответ."]


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Привет! Я ИИ-бот. Напишите сообщение, чтобы начать диалог.\n"
        "Команда /reset очищает контекст разговора."
    )


@dp.message(Command("reset"))
async def reset(message: Message) -> None:
    histories.pop(message.chat.id, None)
    await message.answer("Контекст диалога очищен.")


@dp.message(F.text)
async def respond(message: Message) -> None:
    user_text = (message.text or "").strip()
    if not user_text:
        return

    history = histories[message.chat.id]
    history.append({"role": "user", "content": user_text})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *list(history)]

    try:
        async with ChatActionSender(bot=message.bot, chat_id=message.chat.id, action="typing"):
            result = await groq.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.7,
                max_completion_tokens=1200,
            )
        answer = result.choices[0].message.content or "Не получилось сформировать ответ."
        history.append({"role": "assistant", "content": answer})
        for part in telegram_chunks(answer):
            await message.answer(part)
    except Exception:
        # Avoid logging secrets or sending provider error details to end users.
        logger.exception("Failed to handle a message (chat_id=%s)", message.chat.id)
        # Remove this turn so a later request doesn't inherit a failed prompt.
        if history and history[-1].get("role") == "user":
            history.pop()
        await message.answer("Сейчас не удалось получить ответ. Попробуйте чуть позже.")


async def main() -> None:
    logger.info("Bot is starting; model=%s", MODEL)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
