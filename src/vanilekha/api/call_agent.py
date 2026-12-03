from vanilekha.services.chat_service import process_message
from fastapi import APIRouter, HTTPException

router = APIRouter()


thread_id = 7

@router.post('/call_agent')
def call_agent(query: str):
    response = process_message(thread_id=thread_id, message=query)
    return response