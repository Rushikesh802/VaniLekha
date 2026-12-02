from vanilekha.database.base import Base
from vanilekha.database.connection import engine
from vanilekha.database.models import Customer, WorkRecord


def create_tables() -> None:
    Base.metadata.create_all(
        bind=engine,
        tables=[Customer.__table__, WorkRecord.__table__],
    )


if __name__ == "__main__":
    create_tables()
    print("Database tables created successfully!")