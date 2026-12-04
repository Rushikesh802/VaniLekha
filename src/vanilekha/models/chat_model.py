from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
from vanilekha.schemas.intent_schema import intentSchema
from vanilekha.schemas.data_extraction import dataExtraction
from vanilekha.schemas.find_customer import FindCustomer



load_dotenv()

model = init_chat_model(model='openai/gpt-oss-120b', model_provider='groq')
model2 = init_chat_model(model='command-a-plus-05-2026', model_provider='cohere')

intent_model = model2.with_structured_output(intentSchema)

data_extraction_model = model2.with_structured_output(dataExtraction)

find_customer_model = model2.with_structured_output(FindCustomer)

