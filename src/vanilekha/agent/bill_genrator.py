from vanilekha.agent.state import ChatState
from vanilekha.models.chat_model import find_customer_model, model

def query(state: ChatState):

    farmer_info = find_customer_model.invoke(state['query']).model_dump()

    return {'response': farmer_info}



def data_search(state: ChatState):
    pass


