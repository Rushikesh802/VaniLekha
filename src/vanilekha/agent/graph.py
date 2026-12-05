from langgraph.graph import StateGraph, END, START
from vanilekha.agent.state import ChatState
from vanilekha.agent.data_saver import save_data
from vanilekha.agent.invoice_genrator import pdf_genration
from vanilekha.agent.invoice_manager import invoice_request, confirm_invoice
from vanilekha.agent.work_manager import add_work, confirmation_node, data_validation, ask_missing_fields
from vanilekha.agent.tools import intent_node, check_intent, general_response
from dotenv import load_dotenv
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


load_dotenv()


def agent(checkpointer: AsyncPostgresSaver):

    builder = StateGraph(ChatState)

    # nodes
    builder.add_node('intent_node', intent_node)
    builder.add_node('add_work', add_work)
    builder.add_node('data_validation', data_validation)
    builder.add_node('confirmation_node', confirmation_node)
    builder.add_node('invoice_request', invoice_request)
    builder.add_node('general_response', general_response)
    builder.add_node('ask_missing_fields', ask_missing_fields)
    builder.add_node('save_data', save_data)
    builder.add_node('confirm_invoice',  confirm_invoice)
    builder.add_node('pdf_genration', pdf_genration)

    # edges
    builder.add_edge(START, 'intent_node')
    builder.add_edge('general_response', END)

    # conditional-edge
    builder.add_conditional_edges('intent_node', check_intent)

    # add work flow edges
    builder.add_edge('add_work', 'data_validation')
    builder.add_edge('ask_missing_fields', 'add_work')
    builder.add_edge('save_data', END)

    # invoice request workflow
    builder.add_edge('invoice_request', 'confirm_invoice')
    builder.add_edge('pdf_genration', END)


    graph = builder.compile(checkpointer=checkpointer)

    return graph