from typing import Literal
from langgraph.graph import MessagesState
from vanilekha.schemas.data_extraction import dataExtraction


class ChatState(MessagesState):
    intent: Literal["add_new_work", "query"]

    query: str | None
    response: str | None

    work_data: dataExtraction | None
    missing_fields: list[str]

    is_valid: bool
    confirmed: bool | None

    status: Literal[
        "extracting",
        "waiting_for_fields",
        "waiting_for_confirmation",
        "approved",
        "rejected",
        "saved",
        "completed",
    ]
    
    