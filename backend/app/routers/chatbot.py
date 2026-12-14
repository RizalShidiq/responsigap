from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..rate_limit import rate_limit
from ..schemas import ChatbotQueryRequest, ChatbotQueryResponse
from ..services.chatbot_service import SUGGESTED_QUESTIONS, answer_analytics_question

router = APIRouter(prefix="/api/chatbot", tags=["AI Analytics Chatbot"])
OPERATOR_ROLES = ["Admin", "Staf", "Pimpinan"]


@router.get("/suggestions")
def get_suggestions(_: dict = Depends(require_roles(OPERATOR_ROLES))):
    return {"suggestions": SUGGESTED_QUESTIONS}


@router.post("/query", response_model=ChatbotQueryResponse, dependencies=[Depends(rate_limit("chatbot_query", limit=30, window_seconds=60))])
async def query_chatbot(
    payload: ChatbotQueryRequest,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(OPERATOR_ROLES)),
):
    result = await answer_analytics_question(db, payload.question)
    return ChatbotQueryResponse(**result)
