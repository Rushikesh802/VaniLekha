from vanilekha.services.chat_service import process_message
from fastapi import APIRouter, Request

router = APIRouter()


@router.post('/call_agent')
async def call_agent(request: Request, query: str, thread_id: str = "14"):
    response = await process_message(
        message=query,
        request=request,
        thread_id=thread_id,
    )
    return response