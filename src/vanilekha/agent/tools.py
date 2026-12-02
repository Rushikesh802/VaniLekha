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
    new_data = data_extraction_model.invoke(state['query'])

    old_data = state.get('data')

    if old_data:
        merged_data = old_data.model_dump()
        new_values = new_data.model_dump(exclude_none=True)

        merged_data.update(new_values)

        final_data = dataExtraction(**merged_data)

    else: final_data = new_data


    return {'data' : final_data}

def validate_data(state: ChatState):

    data = state['data']

    required_fields = [
        'name',
        'village',
        'work_type',
        'area_acre'
    ]

    missing = [
        field for field in required_fields
        if getattr(data, field) is None
    ]

    return {
        'missing_fields': missing,
        'response': (
            f"Please provide: {', '.join(missing)}"
            if missing else "Please confirm the work details."
        )
    }

def query(state: ChatState):
    return {'response': 'Your query is resloved'}



