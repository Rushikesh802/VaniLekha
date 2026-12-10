from vanilekha.agent.graph import agent
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from fastapi import Request
from vanilekha.core.config import config


def _confirmation_action(message: str, *, allow_edit: bool) -> str | None:
    normalized = message.strip().casefold().strip(" \t\r\n.,!?।")
    actions = {
        "approve": {
            "approve", "approved", "confirm", "confirmed", "yes", "yes please",
            "yeah", "yep", "sure", "ok", "okay", "हो", "होय", "ठीक आहे",
            "मंजूर", "मंजूर करा", "पुष्टी", "पुष्टी करा", "चालेल",
        },
        "reject": {
            "reject", "rejected", "cancel", "cancelled", "no", "no thanks",
            "nope", "नाही", "नाकार", "नाही करायचे", "रद्द", "रद्द करा",
        },
    }
    if allow_edit:
        actions["edit"] = {
            "edit", "change", "update", "correct",
            "बदल", "बदला", "दुरुस्त करा", "सुधारणा",
        }

    for action, accepted_replies in actions.items():
        if normalized in accepted_replies:
            return action
    return None


async def process_message(
    message: str,
    request: Request,
    thread_id: str | None = None,
):

    chatbot = request.app.state.chatbot
    thread_id = thread_id or request.query_params.get("thread_id")
    thread_config = {
        **config,
        "configurable": {
            **config["configurable"],
            "thread_id": thread_id or config["configurable"]["thread_id"],
        },
    }

    snapshot = await chatbot.aget_state(thread_config)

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
                Command(
                    update={"messages": [HumanMessage(content=message)]},
                    resume={"query": message},
                ),
                config=thread_config
            )

        elif interrupt_data["type"] == "edit-required":

            return await chatbot.ainvoke(
                Command(
                    update={"messages": [HumanMessage(content=message)]},
                    resume={"query": message},
                ),
                config=thread_config
            )

        elif interrupt_data["type"] == "confirmation-required":
            action = _confirmation_action(message, allow_edit=True)
            if action is None:
                return {
                    "response": "कृपया मंजूर, बदल किंवा नाकार यापैकी एकाने उत्तर द्या."
                }
            return await chatbot.ainvoke(
                Command(
                    update={"messages": [HumanMessage(content=message)]},
                    resume={"action": action},
                ),
                config=thread_config
            )

        elif interrupt_data['type'] == 'invoice_confirmation':
            action = _confirmation_action(message, allow_edit=False)
            if action is None:
                return {"response": "कृपया मंजूर किंवा नाकार यापैकी एकाने उत्तर द्या."}
            return await chatbot.ainvoke(
                Command(
                    update={"messages": [HumanMessage(content=message)]},
                    resume={'action': action},
                ),
                config=thread_config
            )

    return await chatbot.ainvoke(
        {
            "query": message,
            "messages": [HumanMessage(content=message)],
            "response": None,
            "work_data": None,
            "missing_fields": [],
            "validation_status": "",
            "validation_error": None,
            "confirmation_status": None,
            "farmer_work_data": None,
            "customer_status": None,
            "invoice_confirmed": None,
        },
        config=thread_config
    )