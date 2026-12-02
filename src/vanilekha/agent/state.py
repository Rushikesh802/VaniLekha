from typing import TypedDict, Literal
from langgraph.graph import MessagesState

class ChatState(TypedDict):

    messages: MessagesState
    sentiment: Literal['add_new_work', 'query']
    query: str
    response: str
    
    