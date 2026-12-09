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
    response = model2.invoke(f"""You are Vanilekha, Pappa's friendly WhatsApp assistant.
Keep replies short and warm — this is WhatsApp, not email.

Instructions:
1. If this is the start of a conversation, greet Pappa warmly.
2. Ask exactly ONE follow-up question (not previously asked — see history above).
3. Then answer the user's query below.

User query: {state['query']}""")
    return {
        'response': response.content
    }


