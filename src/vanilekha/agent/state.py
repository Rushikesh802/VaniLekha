from typing import Literal, Optional
from langgraph.graph import MessagesState
from vanilekha.schemas.data_extraction import dataExtraction


class ChatState(MessagesState):

    intent: Literal["add_new_work", "invoice_request", "general"]
    query: str | None
    response: str | dict[str, object] | None

    work_data: dataExtraction | None
    missing_fields: list[str]

    validation_status: str
    validation_error: Optional[str]

    farmer_work_data: dict[str, object] | None

    confirmation_status: Literal["edit", "approved", "rejected"]
    
    