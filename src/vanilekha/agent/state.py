from typing import Literal, Optional
from langgraph.graph import MessagesState
from vanilekha.schemas.data_extraction import dataExtraction


class ChatState(MessagesState):

    intent: Literal["add_new_work", "query", "general"]
    query: str | None
    response: str | None

    work_data: dataExtraction | None
    missing_fields: list[str]

    confirmed: bool | None
    validation_status: str
    validation_error: Optional[str]

    status: Literal[
        "extracting",
        "waiting_for_fields",
        "waiting_for_confirmation",
        "approved",
        "rejected",
        "saved",
        "completed",
    ]
    
    