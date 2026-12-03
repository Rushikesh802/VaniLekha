from vanilekha.agent.graph import agent
from fastapi import APIRouter, HTTPException

router = APIRouter()

chatbot = agent()

config = {'configurable': {
    'thread_id': 1
}}

@router.post('/call_agent')
def call_agent(query: str):
    try:
        response = chatbot.invoke({'query': query}, config=config)
        return response
    except HTTPException as e:
        raise e
