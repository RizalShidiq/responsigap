from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..schemas import ChatbotQueryRequest, ChatbotQueryResponse
from ..services.chatbot_service import SUGGESTED_QUESTIONS, answer_analytics_question

router = APIRouter(prefix="/api/chatbot", tags=["AI Analytics Chatbot"])


@router.get("/suggestions")
def get_suggestions(_: dict = Depends(get_current_user)):
    return {"suggestions": SUGGESTED_QUESTIONS}


@router.post("/query", response_model=ChatbotQueryResponse)
async def query_chatbot(
    payload: ChatbotQueryRequest,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    result = await answer_analytics_question(db, payload.question)
    return ChatbotQueryResponse(**result)
