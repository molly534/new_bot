import asyncio
import logging
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from routers.auth import router as auth_router
from routers.chat import router as chat_router
from database import SessionLocal
from models import User, ChatSession, Message
from security import decode_token
from schemas import MessageCreate
from pydantic import ValidationError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Учебный чат-бот")

app.include_router(auth_router)
app.include_router(chat_router)
app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


def reply(user_text: str) -> str:
    """Подбирает ответ по ключевым словам в сообщении пользователя."""

    text = (user_text or "").lower().strip()

    if any(word in text for word in (
        "привет", "здравствуй", "добрый день",
        "доброе утро", "добрый вечер"
    )):
        return "Привет! Рад тебя видеть. Чем могу помочь?"

    if "как дела" in text or "как ты" in text:
        return "У меня всё отлично — я готов общаться! А у тебя как?"

    if "погода" in text:
        return "Я пока не умею проверять погоду, но надеюсь, что за окном солнечно!"

    if "имя" in text or "зовут" in text:
        return "Меня зовут Ботти. Приятно познакомиться!"

    if "возраст" in text or "сколько тебе лет" in text:
        return "Я виртуальный помощник, поэтому возраст у меня измеряется версиями программы."

    if "помощь" in text or "что ты умеешь" in text or "команды" in text:
        return (
            "Я умею поддержать беседу! Спроси меня, например: "
            "«Как дела?», «Как тебя зовут?», «Расскажи шутку», "
            "«Что ты умеешь?» или «Который час?»"
        )

    if "шутк" in text or "анекдот" in text:
        return "Почему программисты не любят природу? Там слишком много багов!"

    if "время" in text or "который час" in text:
        from datetime import datetime
        return f"Сейчас {datetime.now().strftime('%H:%M')}."

    if "спасибо" in text or "благодарю" in text:
        return "Всегда пожалуйста! Обращайся ещё."

    if "любим" in text and ("цвет" in text or "цветок" in text):
        return "Мне нравится синий цвет — он напоминает ясное небо."

    if "пока" in text or "до свидания" in text or "увидимся" in text:
        return "До встречи! Хорошего дня!"

    return (
        "Пока я не знаю ответа на это сообщение. "
        "Попробуй спросить о моих возможностях или напиши «помощь»."
    )


@app.get("/")
async def root():
    return RedirectResponse(url="/static/index.html")

@app.websocket("/ws")
@app.websocket("/ws/chat")
async def ws_endpoint(ws: WebSocket):

    # Получаем токен из адреса WebSocket
    token = ws.query_params.get("token")
    username = decode_token(token) if token else None

    db = SessionLocal()

    try:
        # Проверяем пользователя
        user = db.query(User).filter(
            User.username == username
        ).first() if username else None

        if user is None or not user.is_active:
            await ws.close(code=1008)
            return

        await ws.accept()

        # Создаём новую сессию чата
        chat_session = ChatSession(user_id=user.id)

        db.add(chat_session)
        db.commit()
        db.refresh(chat_session)

        logger.info(
            "Пользователь %s подключился. Сессия: %s",
            user.username,
            chat_session.id
        )

        # Отправляем клиенту номер сессии
        await ws.send_json({
            "type": "session",
            "session_id": chat_session.id
        })

        while True:
            payload = await ws.receive_json()


            from pydantic import ValidationError

            request_id = payload.get("id")

            try:
                validated_message = MessageCreate.model_validate({
                    "text": payload.get("text", "")
                })
                message = validated_message.text

            except ValidationError as error:
                await ws.send_json({
                    "id": request_id,
                    "error": "Некорректное сообщение",
                    "details": error.errors()
                })
                continue

            # Сохраняем сообщение пользователя
            user_message = Message(
                session_id=chat_session.id,
                sender="user",
                text=message
            )

            db.add(user_message)
            db.commit()

            # Имитируем набор ответа ботом
            await asyncio.sleep(1.2)

            bot_answer = reply(message)

            # Сохраняем ответ бота
            bot_message = Message(
                session_id=chat_session.id,
                sender="bot",
                text=bot_answer
            )

            db.add(bot_message)
            db.commit()

            # Отправляем ответ браузеру
            await ws.send_json({
                "id": request_id,
                "text": bot_answer
            })

    except WebSocketDisconnect:
        logger.info("Пользователь %s отключился", username)

    except Exception:
        logger.exception("Ошибка во время работы WebSocket")

    finally:
        db.close()
