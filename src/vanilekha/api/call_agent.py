from vanilekha.agent.graph import agent
from fastapi import APIRouter, HTTPException

router = APIRouter()

chatbot = agent()

@router.post('/call_agent')
def call_agent(query: str):
    try:
        response = chatbot.invoke({'query': query})
        return response
    except HTTPException as e:
        raise e
