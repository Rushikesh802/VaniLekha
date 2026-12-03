from .state import ChatState
from vanilekha.models.chat_model import data_extraction_model
from vanilekha.schemas.data_extraction import dataExtraction
from langgraph.types import interrupt
from typing import Literal
from langgraph.types import Command


def add_work(state: ChatState):
    new_data = data_extraction_model.invoke(state['query'])

    old_data = state.get('work_data')

    if old_data:
        merged_data = old_data.model_dump()
        new_values = new_data.model_dump(exclude_none=True)

        merged_data.update(new_values)

        final_data = dataExtraction(**merged_data)

    else: final_data = new_data


    return {'work_data' : final_data}

def ask_missing_fields(state: ChatState):

    result = interrupt({
        "type": "missing-fields",
        "data": state['work_data'].model_dump()
    })

    return {"query": result["query"]}

def data_validation(state: ChatState) -> Command[Literal["ask_missing_fields", "confirmation_node"]]:

    data = state["work_data"]

    required_fields = {
        "farmer_name": "farmer_name",
        "work_type": "work_type",
        "area": "area_acre",
        "village": "village",
    }

    missing_fields = [
        field for field, attribute in required_fields.items()
        if getattr(data, attribute) is None
        or getattr(data, attribute) == ""
    ]

    if missing_fields:
        return Command(
            update={
                "missing_fields": missing_fields,
                "validation_status": "incomplete"
            },
            goto="ask_missing_fields"
        )

    return Command(
        update={
            "validation_status": "valid",
            "missing_fields": [],
            "validation_error": None
        },
        goto="confirmation_node"
    )

def confirmation_node(state: ChatState):


    response = interrupt({
        'type': 'confirmation-required',
        'message': 'Please confirm this farm work record',
        'data': state['work_data'].model_dump()
        }
    )

    return {'confirmed': response['confirmed']}

