import unittest
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.resolution import Resolution
from app.models.telegram_token import TelegramLinkToken
from app.models.ticket import Ticket
from app.models.user import User
from app.routers import telegram_token
from app.tg_service.telegram_link import consume_telegram_link


class ConsumeTelegramLinkTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.user = User(username="test-user", hashed_password="test-hash")
        self.db.add(self.user)
        self.db.flush()

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_consumes_unexpired_token_and_links_user_once(self):
        self.db.add(
            TelegramLinkToken(
                token="link-token",
                user_id=self.user.id,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            )
        )
        self.db.commit()

        result = consume_telegram_link(self.db, "link-token", 12345, "telegram-user")

        self.assertIn("успішно", result)
        self.assertEqual(self.user.telegram_id, 12345)
        self.assertEqual(self.user.telegram_username, "telegram-user")
        self.assertIsNone(
            self.db.scalar(
                select(TelegramLinkToken).where(
                    TelegramLinkToken.token == "link-token"
                )
            )
        )
        self.assertIn(
            "недійсне",
            consume_telegram_link(self.db, "link-token", 12345, "telegram-user"),
        )

    def test_expired_token_is_removed_without_linking_user(self):
        self.db.add(
            TelegramLinkToken(
                token="expired-token",
                user_id=self.user.id,
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
            )
        )
        self.db.commit()

        result = consume_telegram_link(
            self.db, "expired-token", 12345, "telegram-user"
        )

        self.assertIn("минув", result)
        self.assertIsNone(self.user.telegram_id)
        self.assertIsNone(
            self.db.scalar(
                select(TelegramLinkToken).where(
                    TelegramLinkToken.token == "expired-token"
                )
            )
        )

    def test_link_endpoint_returns_and_persists_deep_link_token(self):
        previous_bot_token = telegram_token.BOT_TOKEN
        telegram_token.BOT_TOKEN = "configured-for-test"
        self.addCleanup(setattr, telegram_token, "BOT_TOKEN", previous_bot_token)

        response = telegram_token.generate_telegram_link(
            self.user.id,
            self.db,
            self.user,
        )

        parsed_url = urlparse(response.url)
        token_value = parse_qs(parsed_url.query)["start"][0]
        saved_token = self.db.scalar(
            select(TelegramLinkToken).where(TelegramLinkToken.token == token_value)
        )
        self.assertEqual(parsed_url.netloc, "t.me")
        self.assertEqual(parsed_url.path, "/aio_goiteen_bot")
        self.assertIsNotNone(saved_token)
        if saved_token is None:
            self.fail("Deep-link token was not stored")
        self.assertEqual(saved_token.user_id, self.user.id)
        expires_at = saved_token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        self.assertGreater(expires_at, datetime.now(timezone.utc))


if __name__ == "__main__":
    unittest.main()
