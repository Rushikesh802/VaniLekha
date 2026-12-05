from typing import Literal, Optional, List
from langgraph.graph import MessagesState
from vanilekha.schemas.data_extraction import dataExtraction


class ChatState(MessagesState):

    intent: Literal["add_new_work", "invoice_request", "general"]
    query: str | None
    response: str | dict[str, object] | None

    work_data: dataExtraction | dict[str, object] | None
    missing_fields: list[str]

    validation_status: str
    validation_error: Optional[str]

    farmer_work_data: dict[str, object] | None

    confirmation_status: Literal["edit", "approved", "rejected"]
    farmers: List


def get_work_data(state: ChatState) -> dataExtraction | None:
    work_data = state.get("work_data")
    if work_data is None:
        return None
    return dataExtraction.model_validate(work_data)
    
    