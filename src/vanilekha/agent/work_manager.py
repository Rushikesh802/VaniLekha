from .state import ChatState
from vanilekha.models.chat_model import data_extraction_model
from vanilekha.schemas.data_extraction import dataExtraction
from langgraph.graph.state import END
from langgraph.types import interrupt
from typing import Literal
from langgraph.types import Command

REQUIRED_FIELDS = {
    "farmer_name": "farmer_name",
    "work_type": "work_type",
    "area": "area_acre",
    "village": "village",
}

def add_work(state: ChatState):
    old_data = state.get('work_data')

    if old_data:
        missing_fields = state.get("missing_fields", [])
        extraction_query = state["query"]

        if missing_fields:
            extraction_query = (
                "Update this farm-work record using the user's latest reply. "
                "The assistant asked for these missing fields: "
                f"{', '.join(missing_fields)}. "
                f"Existing record: {old_data.model_dump()}. "
                "Interpret a short reply as an answer to the missing field or "
                "fields. Extract only information supplied in the latest reply. "
                f"Latest reply: {state['query']}"
            )

        new_data = data_extraction_model.invoke(extraction_query)
        merged_data = old_data.model_dump()
        new_values = new_data.model_dump(exclude_none=True)

        if missing_fields:
            
            requested_attributes = {
            REQUIRED_FIELDS[field]
            for field in missing_fields
        }
            new_values = {
                field: value
                for field, value in new_values.items()
                if field in requested_attributes
            }

        merged_data.update(new_values)

        final_data = dataExtraction(**merged_data)

    else:
        final_data = data_extraction_model.invoke(state['query'])


    return {'work_data' : final_data}

def ask_missing_fields(state: ChatState):

    interrupt_type = "edit-required" if not state["missing_fields"] else "missing-fields"
    result = interrupt({
        "type": interrupt_type,
        "data": state['work_data'].model_dump(),
        "missing_fields": state["missing_fields"],
        "message": (
            "Please tell me what you want to edit"
            if interrupt_type == "edit-required"
            else "Please provide the missing fields"
        ),
    })

    return {"query": result["query"]}

def data_validation(state: ChatState) -> Command[Literal["ask_missing_fields", "confirmation_node"]]:

    data = state["work_data"]


    missing_fields = [
        field for field, attribute in REQUIRED_FIELDS.items()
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

def confirmation_node(state: ChatState) -> Literal["save_data", 'END', "ask_missing_fields"]:

    interrupt_payload = {
        'type': 'confirmation-required',
        'message': 'Please confirm this farm work record',
        'data': state['work_data'].model_dump(),
        "actions": ["approve", "edit", "reject"]
    }

    while True:
        response = interrupt(interrupt_payload)
        raw_action = str(response.get("action", "")).strip().lower()

        action_aliases = {
            "approve": "approve",
            "approved": "approve",
            "yes": "approve",
            "y": "approve",
            "confirm": "approve",
            "edit": "edit",
            "change": "edit",
            "modify": "edit",
            "reject": "reject",
            "rejected": "reject",
            "no": "reject",
            "n": "reject",
            "cancel": "reject",
        }
        action = action_aliases.get(raw_action)

        if action:
            break

        interrupt_payload = {
            **interrupt_payload,
            "error": "Invalid response. Use approve, edit, or reject.",
        }

    if action == 'approve':
        return Command(
            update={
            'confirmation_status': 'approved',
        },
        goto='save_data')

    elif action == 'edit':
        return Command(
            update={
            'confirmation_status': 'edit'
        },
        goto='ask_missing_fields')

    else: 
        return Command(
            update={'confirmation_status': 'rejected'},
            goto=END)


