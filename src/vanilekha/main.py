from fastapi import FastAPI
from sqlalchemy import text
from vanilekha.api import  call_agent


app = FastAPI()

@app.get('/')
def home():
    return 'hello'

app.include_router(router=call_agent.router)