from .state import ChatState
from vanilekha.models.chat_model import data_extraction_model
from vanilekha.schemas.data_extraction import dataExtraction
from langgraph.types import interrupt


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

def ask_missing_fields(state: ChatState):

    response = interrupt({
        "type": "missing-fields",
        "message": state["response"],
        "data": state["data"].model_dump()
    })

    return {"query": response["query"]}

def validate_data(state: ChatState):

    data = state["data"]

    required_fields = [
        "name",
        "village",
        "work_type",
        "area_acre"
    ]

    missing = [
        field for field in required_fields
        if getattr(data, field) is None
    ]

    if missing:
        return {
            "missing_fields": missing,
            "status": "incomplete",
            "response": f"Please provide: {', '.join(missing)}"
        }

    return {
        "missing_fields": [],
        "status": "valid"
    }

def check_validation(state: ChatState):

    if state["status"] == "incomplete":
        return "ask_missing"

    else: return "confirmation_node"

def confirmation_node(state: ChatState):


    response = interrupt({
        'type': 'confirmation-required',
        'message': 'Please confirm this farm work record',
        'data': state['data'].model_dump()
        }
    )

    return {'confirmed': response['confirmed']}

