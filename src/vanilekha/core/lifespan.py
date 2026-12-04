from contextlib import asynccontextmanager
from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from vanilekha.agent.graph import agent
import os

DB_URL = os.environ['DATABASE_URL']

@asynccontextmanager
async def lifespan(app: FastAPI):

    async with AsyncPostgresSaver.from_conn_string(DB_URL) as checkpointer:

        print('Application starting ...')

        await checkpointer.setup()

        app.state.chatbot = agent(checkpointer=checkpointer)

        print('VaniLekha application started successfully!!')

        yield

        print("VaniLekha application shutting down")





