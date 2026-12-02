from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
from .state import ChatState
from vanilekha.schemas.intent_schema import intentSchema
from vanilekha.schemas.data_extraction import dataExtraction


load_dotenv()

model = init_chat_model(model='openai/gpt-oss-20b', model_provider='groq')

intent_model = model.with_structured_output(intentSchema)

data_extraction_model = model.with_structured_output(dataExtraction)

def intent_node(state: ChatState):

    sentiment = intent_model.invoke(input=state['query'])
    return {'sentiment': sentiment.intent}

def check_intent(state: ChatState):

    if state['sentiment'] == 'add_new_work':
        return 'add_work'

    else: return 'query'


def add_work(state: ChatState):
    data = data_extraction_model.invoke(state['query'])
    return {'data' : data}


def query(state: ChatState):
    return {'response': 'Your query is resloved'}



