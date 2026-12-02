from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os
load_dotenv()

ps = os.environ['DATABASE_PASSWORD']


database_url = URL.create(
    drivername="postgresql+psycopg",
    username="postgres.zwnvxxghhbrpcnypyooh",
    password=ps,
    host="aws-1-ap-northeast-1.pooler.supabase.com",
    port=5432,
    database="postgres"
)



engine = create_engine(
    url=database_url,

    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()