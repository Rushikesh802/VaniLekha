from .state import ChatState
from vanilekha.models.chat_model import intent_model, model2

def intent_node(state: ChatState):
    query = state["query"]
    result = intent_model.invoke(input=query)
    return {'intent': result.intent}

def check_intent(state: ChatState):

    if state['intent'] == 'add_new_work':
        return 'add_work'

    if state['intent'] == 'general':
        return 'general_response'

    return 'query'


def query(state: ChatState):
    return {'response': 'Your query is resloved'}


def general_response(state: ChatState):

    query = state['query']

    response = model2.invoke(query)

    return {
        'response': response.content
    }


