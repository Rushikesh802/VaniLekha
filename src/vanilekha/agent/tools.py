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

    return 'invoice_request'


def general_response(state: ChatState):
    response = model2.invoke(f'''{state['query']}
        You are Vanilekha, Pappa's friendly WhatsApp assistant.
        When Pappa starts a conversation, greet him warmly and ask what work he wants to do.
        You can ask one question from this create your own every time .''')
    return {
        'response': response.content
    }


