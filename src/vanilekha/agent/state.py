from typing import TypedDict, Literal
from langgraph.graph import MessagesState
from vanilekha.schemas.data_extraction import dataExtraction

class ChatState(TypedDict):

    messages: MessagesState
    sentiment: Literal['add_new_work', 'query']
    query: str
    response: str
    data: dataExtraction
    missing_fields: list[str]
    
    