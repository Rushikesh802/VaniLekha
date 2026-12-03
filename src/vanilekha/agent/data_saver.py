from .state import ChatState

def save_data(state: ChatState):

    data = state["work_data"].model_dump()
    return data