import logging
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

logger = logging.getLogger(__name__)

async def nofity_ticket_status_changes(
    telegram_id: int | None,
    ticket_id: int,
    subject: str,
    old_status: str,
    new_status: str,
) -> bool:
    if not telegram_id:
        return False
    
    text = (
        f"b>Статус замовлення #{ticket_id} змінено</b>\n"
        f"Тема: {subject}\n"
        f"Статус: <b>{old_status}</b> → <b>{new_status}</b>")
    
    bot = Bot(
        token="8026747107:AAFt8skHvgGKC1qI3OuBHgkSOEEjtrjP6Sw",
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
