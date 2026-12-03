from vanilekha.agent.graph import agent
from langgraph.types import Command
chatbot = agent()


def process_message(thread_id: str, message: str):

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    snapshot = chatbot.get_state(config)

    if snapshot.tasks and any(
        task.interrupts for task in snapshot.tasks
    ):

        interrupt_data = next(
            interrupt.value
            for task in snapshot.tasks
            for interrupt in task.interrupts
        )

        if interrupt_data["type"] == "missing-fields":

            return chatbot.invoke(
                Command(resume={"query": message}),
                config=config
            )

        elif interrupt_data["type"] == "confirmation-required":

            # Confirmation parsing should be handled separately.
            return chatbot.invoke(
                Command(resume={"confirmed": message}),
                config=config
            )

    return chatbot.invoke(
        {"query": message},
        config=config
    )