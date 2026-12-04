from .state import ChatState
from vanilekha.models.chat_model import intent_model, model2
from .prompts import general_query

def intent_node(state: ChatState):
    query = state["query"]
    result = intent_model.invoke(input=query)
    return {'intent': result.intent}

def check_intent(state: ChatState):

    if state['intent'] == 'add_new_work':
        return 'add_work'

    if state['intent'] == 'general':
        return 'general_response'

    return 'invoice_request'


def general_response(state: ChatState):

    query = state['query']
    chain = general_query | model2
    response = chain.invoke(query)
    return {
        'response': response.content
    }


