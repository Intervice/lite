from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy.orm import Session
import httpx
import os
import secrets

from app.database import get_db  # твій генератор сесії
from app.models.telegram_token import TelegramLinkToken
from app.models.user import User
from app.dependencies import get_current_user
from app.tg_service.telegram_link import consume_telegram_link

router = APIRouter(tags=["Telegram"])

BOT_TOKEN = os.getenv("BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME", "aio_goiteen_bot")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")


class LinkUrlResponse(BaseModel):
    url: str

async def send_tg_message(chat_id: int, text: str) -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is required to send Telegram messages")
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text},
        )
        response.raise_for_status()

@router.post("/users/{user_id}/telegram-link", response_model=LinkUrlResponse)
def generate_telegram_link(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    if not BOT_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram bot is not configured",
        )

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Прибираємо старі токени цього користувача, щоб не накопичувалися
    db.execute(delete(TelegramLinkToken).where(TelegramLinkToken.user_id == user.id))

    token = secrets.token_urlsafe(24)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    db.add(TelegramLinkToken(token=token, user_id=user.id, expires_at=expires_at))
    db.commit()

    return LinkUrlResponse(url=f"https://t.me/{BOT_USERNAME}?start={token}")


@router.post("/webhooks/telegram")
async def telegram_webhook(request: Request, session: Session = Depends(get_db)):
    if not WEBHOOK_SECRET or request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid secret")

    payload = await request.json()
    message = payload.get("message")
    if not message or "text" not in message:
        return {"ok": True}

    text = message["text"].strip()
    tg_user = message.get("from", {})
    tg_id = tg_user.get("id") or message.get("chat", {}).get("id")
    tg_username = tg_user.get("username")

    if not tg_id:
        return {"ok": True}

    parts = text.split(maxsplit=1)
    command = parts[0].split("@", maxsplit=1)[0]
    if command != "/start":
        return {"ok": True}
    if len(parts) < 2:
        await send_tg_message(tg_id, "Відкрийте посилання з профілю на сайті, щоб прив'язати акаунт.")
        return {"ok": True}

    token_value = parts[1].strip()
    response_text = consume_telegram_link(
        session,
        token_value,
        tg_id,
        tg_username,
    )
    await send_tg_message(tg_id, response_text)
    return {"ok": True}
