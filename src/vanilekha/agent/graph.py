from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, END, START
from vanilekha.agent.state import ChatState
from vanilekha.agent.tools import intent_node
from dotenv import load_dotenv

load_dotenv()

chat_model = init_chat_model(model='openai/gpt-oss-120b', model_provider='groq')





builder = StateGraph(ChatState)


builder.add_node('intent_node', intent_node)

builder.add_edge(START, 'intent_node')
builder.add_edge('intent_node', END)

graph = builder.compile()

i = {'query': 'add sunil patil 10 acre roto'}

r = graph.invoke(i)

print(r)