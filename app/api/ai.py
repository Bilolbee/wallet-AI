from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.database import get_db
from app.models.entities import User
from app.schemas.contracts import ChatIn, ChatOut
from app.services.chat import chat_finance_coach

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/chat", response_model=ChatOut)
def ai_chat(payload: ChatIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = chat_finance_coach(db, current_user.id, payload.message)
    return ChatOut(**result)
