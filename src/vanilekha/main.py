from fastapi import FastAPI
from sqlalchemy import text
from vanilekha.api.health import router


app = FastAPI()

@app.get('/')
def home():
    return 'hello'

app.include_router(router)
