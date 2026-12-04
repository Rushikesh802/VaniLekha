from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from vanilekha.core.config import Settings
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass

settings = Settings()
database_url = settings.database_url.get_secret_value()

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