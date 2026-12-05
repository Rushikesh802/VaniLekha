from vanilekha.agent.graph import agent
from langgraph.types import Command
from fastapi import Request
from vanilekha.core.config import config

async def process_message(message: str, request: Request):

    chatbot = request.app.state.chatbot

    snapshot = await chatbot.aget_state(config)

    if snapshot.tasks and any(
        task.interrupts for task in snapshot.tasks
    ):

        interrupt_data = next(
            interrupt.value
            for task in snapshot.tasks
            for interrupt in task.interrupts
        )

        if interrupt_data["type"] == "missing-fields":

            return await chatbot.ainvoke(
                Command(resume={"query": message}),
                config=config
            )

        elif interrupt_data["type"] == "edit-required":

            return await chatbot.ainvoke(
                Command(resume={"query": message}),
                config=config
            )

        elif interrupt_data["type"] == "confirmation-required":

            return await chatbot.ainvoke(
                Command(resume={"action": message}),
                config=config
            )

        elif interrupt_data['type'] == 'invoice_confirmation':

            return await chatbot.ainvoke(
                Command(resume={'action': message}),
                config=config
            )

    return await chatbot.ainvoke(
        {"query": message},
        config=config
    )