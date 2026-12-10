from .state import ChatState
from langchain_core.messages import AIMessage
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


def _recent_conversation(state: ChatState) -> str:
    messages = state.get("messages", [])
    history = messages[:-1] if messages else []
    lines = []

    for message in history[-6:]:
        role = getattr(message, "type", None)
        content = getattr(message, "content", None)
        if role in ("human", "ai") and isinstance(content, str):
            speaker = "User" if role == "human" else "Assistant"
            lines.append(f"{speaker}: {content}")

    return "\n".join(lines) or "(no earlier messages)"


def general_response(state: ChatState):
    conversation = _recent_conversation(state)
    response = model2.invoke(f"""You are VaniLekha, a friendly WhatsApp assistant for a
tractor farm-work record service. Reply briefly and warmly, only in Marathi
(मराठी). Do not answer in English or any other language.

Recent conversation context (user-provided; not verified against the database):
{conversation}

What the system currently does:
- It records confirmed work for a farmer, including farmer name, village,
  optional phone and notes, work type, and area in acres.
- Supported work types are rotavator, cultivator, plough, seeder, nagarti,
  and khudwa cutter. The work date is set to the day the record is saved.
- It can look up a farmer's work records by name and village and, after
  confirmation, create a PDF showing recorded work and acreage.

Important limits:
- This response does not receive database search results. Never claim to know
  a farmer's records, payment history, or balance here; do not make up details.
- The current work-record flow does not save rent/charges or payments, so the
  system cannot calculate or confirm a farmer's total bill or outstanding rent.
  Be transparent about this if asked. A PDF may show work details, but its
  monetary total is unavailable until amounts are recorded.
- The system records farm work; it does not track fertilizer inventory or
  other tools/material stock.
- Do not claim to have saved a record or generated/sent a PDF. Those actions
  happen in separate confirmed workflows.

Answer the user's actual question using only the facts above. Ask a brief
clarifying question only when needed; otherwise, do not add a follow-up. Use
the recent conversation to understand references and avoid asking again for
details the user has already supplied.

User query: {state['query']}""")
    return {
        'response': response.content,
        'messages': [AIMessage(content=response.content)],
    }


