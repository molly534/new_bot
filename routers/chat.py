
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import User, ChatSession, Message

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/session")
async def create_chat_session(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        new_session = ChatSession(user_id=current_user.id)

        db.add(new_session)
        db.commit()
        db.refresh(new_session)

        return {
            "message": "Чат-сессия успешно создана",
            "session_id": new_session.id
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Не удалось создать чат-сессию"
        )

@router.get("/history/{session_id}")
async def get_chat_history(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    chat_session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()

    if chat_session is None:
        raise HTTPException(
            status_code=404,
            detail="Сессия не найдена"
        )

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at, Message.id).all()

    return {
        "session_id": session_id,
        "messages": [
            {
                "id": message.id,
                "sender": message.sender,
                "text": message.text,
                "created_at": message.created_at.isoformat()
            }
            for message in messages
        ]
    }
