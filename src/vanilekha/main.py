from fastapi import FastAPI
from vanilekha.core.lifespan import lifespan
from vanilekha.api import  call_agent


app = FastAPI(
    lifespan=lifespan,
    title='VaniLekha',
)

@app.get('/')
def home():
    return 'hello'

app.include_router(router=call_agent.router)