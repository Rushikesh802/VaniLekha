from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, END, START
from vanilekha.agent.state import ChatState
from vanilekha.agent.work_manager import add_work, validate_data, confirmation_node, check_validation, ask_missing_fields
from vanilekha.agent.tools import intent_node, check_intent, query
from dotenv import load_dotenv

load_dotenv()

chat_model = init_chat_model(model='openai/gpt-oss-120b', model_provider='groq')


builder = StateGraph(ChatState)

# nodes
builder.add_node('intent_node', intent_node)
builder.add_node('add_work', add_work)
builder.add_node('data_validation', validate_data)
builder.add_node('confirmation_node', confirmation_node)
builder.add_node('query', query)
builder.add_node('ask_missing', ask_missing_fields)

# edges
builder.add_edge(START, 'intent_node')

# conditional-edge
builder.add_conditional_edges('intent_node', check_intent)
builder.add_conditional_edges('data_validation', check_validation)


# add work flow edges
builder.add_edge('add_work', 'data_validation')
builder.add_edge('confirmation_node', END)
builder.add_edge('ask_missing', 'add_work')


# quer-resolved workflow
builder.add_edge('query', END)


graph = builder.compile()

config = {'configurable': {'thread_id': 1}}
i = {'query': 'sunil patil 10 acre cultivator  '}

r = graph.invoke(i, config)


print(r)
