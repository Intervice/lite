import logging
import asyncio
import os

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import Message

from app.database import SessionLocal
from app.tg_service.telegram_link import consume_telegram_link

logger = logging.getLogger(__name__)

link_router = Router()


@link_router.message(CommandStart())
async def handle_start(message: Message, command: CommandObject) -> None:
    if not message.from_user:
        return

    if not command.args:
        await message.answer(
            "Відкрийте посилання з профілю на сайті, щоб прив'язати акаунт."
        )
        return

    with SessionLocal() as db:
        response_text = consume_telegram_link(
            db,
            command.args.strip(),
            message.from_user.id,
            message.from_user.username,
        )
    await message.answer(response_text)


async def start_bot() -> None:
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        logger.warning("Telegram bot is disabled because BOT_TOKEN is not configured")
        return

    bot = Bot(
        token=bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        webhook_url = os.getenv("TELEGRAM_WEBHOOK_URL")
        if webhook_url:
            webhook_secret = os.getenv("WEBHOOK_SECRET")
            if not webhook_secret:
                raise RuntimeError(
                    "WEBHOOK_SECRET is required when TELEGRAM_WEBHOOK_URL is set"
                )
            await bot.set_webhook(
                webhook_url,
                secret_token=webhook_secret,
            )
            await asyncio.Event().wait()
            return

        webhook_info = await bot.get_webhook_info()
        if webhook_info.url:
            raise RuntimeError(
                "A Telegram webhook is already configured; set "
                "TELEGRAM_WEBHOOK_URL or remove the existing webhook"
            )

        dispatcher = Dispatcher()
        dispatcher.include_router(link_router)
        await dispatcher.start_polling(bot)
    except Exception:
        logger.exception("Telegram bot stopped unexpectedly")
        raise
    finally:
        await bot.session.close()

async def nofity_ticket_status_changes(
    telegram_id: int | None,
    ticket_id: int,
    subject: str,
    old_status: str,
    new_status: str,
) -> bool:
    if not telegram_id:
        return False

    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        logger.error("Cannot send Telegram notification: BOT_TOKEN is not configured")
        return False
    
    text = (
        f"<b>Статус замовлення #{ticket_id} змінено</b>\n"
        f"Тема: {subject}\n"
        f"Статус: <b>{old_status}</b> → <b>{new_status}</b>")
    
    bot = Bot(
        token=bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try: 
        await bot.send_message(chat_id=telegram_id, text=text)
        return True
    except Exception:
        logger.exception(f"Не вдалося надіслати сповіщення в Telegram (chat_id={telegram_id}, ticket_id={ticket_id})",)
        return False
    finally:
        await bot.session.close() 
