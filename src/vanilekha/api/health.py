from sqlalchemy import text
from fastapi import APIRouter, status
from vanilekha.database.connection import engine



router = APIRouter()

def check_database():

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {
        "status": "connected",
        "database": "Supabase PostgreSQL"
    }

@router.get('/health')
def health():
    db = check_database()
    return {'database_health': {db}, 'api_status': status.HTTP_200_OK}