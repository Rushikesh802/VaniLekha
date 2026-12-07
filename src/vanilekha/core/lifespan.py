from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from vanilekha.api.table_creation import create_tables
from vanilekha.agent.graph import agent
from vanilekha.core.config import Settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    app.state.settings = settings
    create_tables()

    async with AsyncPostgresSaver.from_conn_string(
        settings.database_url.get_secret_value()
    ) as checkpointer:
        await checkpointer.setup()
        app.state.chatbot = agent(checkpointer=checkpointer)

        yield

