from .state import ChatState
from vanilekha.models.chat_model import intent_model

def intent_node(state: ChatState):

    result = intent_model.invoke(input=state['query'])
    return {'intent': result.intent}

def check_intent(state: ChatState):

    if state['intent'] == 'add_new_work':
        return 'add_work'

    else: return 'query'


def query(state: ChatState):
    return {'response': 'Your query is resloved'}



