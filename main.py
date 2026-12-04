import logging
from dotenv import load_dotenv

load_dotenv()
from fastapi import FastAPI, Depends, Request, status, Form, File, UploadFile, Request, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from urllib.parse import quote
from contextlib import asynccontextmanager
import asyncio

from app.routers import ticket, user, telegram_token, templates
from app.database import init_db, SessionLocal, select
from app.security import hash_password
from app.models.user import User, UserRole
from app.dependencies import get_any_user
from app.models.telegram_token import TelegramLinkToken
from app.models.ticket import Ticket, TicketStatus
from app.models.resolution import Resolution
from app.tg_service.telegram_notify import start_bot

logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s | %(filename)s - %(message)s',
        handlers=[
            logging.FileHandler("project_logger.log", mode="a", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )



def create_default_admin():
    with SessionLocal() as db:
        existing_admin = db.scalar(select(User).where(User.username == "admin"))
        if not existing_admin:
            admin = User(
                username="admin",
                hashed_password=hash_password("admin123"),
                role=UserRole.ADMIN,
            )
            db.add(admin)
            db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    create_default_admin()
    bot_task = asyncio.create_task(start_bot())
    try:
        yield
    finally:
        bot_task.cancel()
        try:
            await bot_task
        except asyncio.CancelledError:
            pass
        
app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(ticket.router)
app.include_router(user.router)
app.include_router(telegram_token.router)

@app.exception_handler(HTTPException)
async def handle_http_exception(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        error = quote(str(exc.detail))
        response = RedirectResponse(f"/user/login?error={error}", status_code=303)
        response.delete_cookie("access_token")
        return response
    elif exc.status_code == 303:
        location = exc.headers.get("Location") if exc.headers else None
        if location:
            return RedirectResponse(location, status_code=303)
    elif exc.status_code == 403:
        return templates.TemplateResponse(
            request=request,
            name="403.html"
        )
    return JSONResponse(
        content={
            "detail": exc.detail,
        },
        status_code=exc.status_code
    )

@app.get("/health")
async def health_check():
    return {"message": "main router"}

@app.get("/")
async def main_page(
    request: Request,
    current_user: User | None = Depends(get_any_user)):
    return templates.TemplateResponse(
        request=request,
        name="main.html",
        context={
            "current_user": current_user
        }
    )


"""
Крок 1. Моделі бази даних (3 таблиці)

Створи базу даних на локальному SQLite з трьома моделями:
User (users) — учасники системи:
id: первинний ключ (int).
username: рядок до 50 символів, унікальний.
is_support: прапорець (bool, за замовчуванням False). 
Якщо False — звичайний користувач, якщо True — спеціаліст підтримки.
Зв'язки (relationship): created_tickets та assigned_tickets.

Ticket (tickets) — звернення користувача:
id: первинний ключ (int).
subject: тема звернення (рядок до 200 символів).
description: опис проблеми (рядок до 1000 символів).
status: статус ("open", "in_progress", "closed", за замовчуванням "open").
author_id: зовнішній ключ (ForeignKey("users.id"), обов'язковий) — хто створив тікет.
support_id: зовнішній ключ (ForeignKey("users.id"), nullable=True) — хто взяв тікет у роботу.
Зв'язки (relationship): author, support та resolution (зв'язок 1:1 до Resolution, uselist=False).

Resolution (resolutions) — фінальний звіт про вирішення проблеми:
id: первинний ключ (int).
solution_text: текст рішення (рядок до 1000 символів).
created_at: дата закриття (datetime, за замовчуванням datetime.now).
ticket_id: зовнішній ключ (ForeignKey("tickets.id"), unique=True, обов'язковий).

Зв'язок (relationship): 
ticket.(Примітка: для старту можеш додати 2 тестових користувачів у БД автоматично при запуску 
програми — одного клієнта і одного спеціаліста підтримки, щоб не витрачати час на форму реєстрації).

Крок 2. HTML-шаблони (3 базові сторінки у папці templates/)
Створи максимально прості HTML-шаблони без зайвих стилів (чистий HTML або базовий Bootstrap):

index.html (Головна сторінка — список усіх тікетів):
Виводить список усіх звернень циклом {% for ticket in tickets %} (тема, статус, автор, призначений спеціаліст).
Кнопка/посилання «Створити нове звернення» (/tickets/create).
Посилання на сторінку кожного тікета (/tickets/{{ ticket.id }}).

create_ticket.html (Форма створення звернення):
<form action="/tickets/create" method="post">
Поле subject (<input type="text" name="subject" required>).
Поле description (<textarea name="description" required></textarea>).
Вибір автора <select name="author_id"> (або приховане поле з ID тестового клієнта).

ticket_detail.html (Сторінка одного тікета та дії з ним):
Відображає повний опис тікета, його поточний статус і відповідального спеціаліста.
Блок дій (показується умовами {% if ... %}):

Якщо ticket.status == "open": форма з кнопкою «Взяти в роботу» 
(POST /tickets/{{ ticket.id }}/assign), 
яка передає support_id.

Якщо ticket.status == "in_progress": форма закриття тікета 
(POST /tickets/{{ ticket.id }}/close) 
з полем <textarea name="solution_text"> та кнопкою «Закрити тікет».

Якщо ticket.status == "closed" і є ticket.resolution: виводить блок із фінальним 
звітом {{ ticket.resolution.solution_text }} та датою закриття.


Крок 3. Маршрути FastAPI (Jinja2Templates + RedirectResponse)
Реалізуй 5 простих маршрутів із використанням RedirectResponse(..., status_code=303) 
після кожної POST-форми:

GET / — дістає всі тікети з БД і рендерить index.html.
GET /tickets/create — рендерить порожню форму create_ticket.html.
POST /tickets/create — приймає subject: str = Form(...), description: str = Form(...), 
author_id: int = Form(...), створює тікет у БД і робить редірект на /.

POST /tickets/{ticket_id}/assign — приймає support_id: int = Form(...), призначає спеціаліста 
на тікет, змінює статус на "in_progress" і робить редірект назад на /tickets/{ticket_id}.

POST /tickets/{ticket_id}/close — приймає solution_text: str = Form(...), створює запис у 
таблиці resolutions, змінює статус тікета на "closed" і робить редірект на /tickets/{ticket_id}.

Чек-лист для самоперевірки
Відкрий / перейди на створення тікета заповни форму переконайся, що тебе перекинуло на головну, 
а новий тікет з'явився зі статусом open.Зайди всередину тікета натисни «Взяти в роботу» сторінка оновиться, 
статус стане in_progress, а замість кнопки призначення з'явиться форма для тексту рішення.

Введи текст рішення і натисни «Закрити тікет» сторінка оновиться, статус стане closed, 
а на екрані з'явиться збережений запис із таблиці resolutions.

"""