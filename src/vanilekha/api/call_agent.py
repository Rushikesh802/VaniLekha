from vanilekha.services.chat_service import process_message
from fastapi import APIRouter

router = APIRouter()


@router.post('/call_agent')
def call_agent(query: str, thread_id: str = "14"):
    response = process_message(thread_id=thread_id, message=query)
    return response