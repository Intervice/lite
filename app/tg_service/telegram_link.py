from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.telegram_token import TelegramLinkToken
from app.models.user import User


def consume_telegram_link(
    db: Session,
    token_value: str,
    telegram_id: int,
    telegram_username: str | None,
) -> str:
    link_token = db.scalar(
        select(TelegramLinkToken).where(TelegramLinkToken.token == token_value)
    )
    if not link_token:
        return "Посилання недійсне або вже використане."

    expires_at = link_token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < datetime.now(timezone.utc):
        db.delete(link_token)
        db.commit()
        return "Термін дії посилання минув. Згенеруйте нове на сайті."

    user = db.get(User, link_token.user_id)
    if not user:
        return "Користувача не знайдено."

    user.telegram_id = telegram_id
    user.telegram_username = telegram_username
    db.delete(link_token)
    db.commit()
    return "Акаунт успішно прив'язано! Тепер ви отримуватимете сповіщення."
