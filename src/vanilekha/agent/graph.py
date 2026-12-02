from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, END, START
from vanilekha.agent.state import ChatState
from vanilekha.agent.tools import intent_node, check_intent, add_work, query, validate_data
from dotenv import load_dotenv

load_dotenv()

chat_model = init_chat_model(model='openai/gpt-oss-120b', model_provider='groq')


builder = StateGraph(ChatState)


builder.add_node('intent_node', intent_node)
builder.add_node('add_work', add_work)
builder.add_node('data_validation', validate_data)
builder.add_node('query', query)

builder.add_edge(START, 'intent_node')
builder.add_conditional_edges('intent_node', check_intent)
builder.add_edge('query', END)
builder.add_edge('add_work', 'data_validation')
builder.add_edge('data_validation', END)

graph = builder.compile()

i = {'query': 'sunil patil 10 acre cultivator '}

r = graph.invoke(i)


print(r)
print(r['data'])