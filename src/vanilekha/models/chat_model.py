from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
from vanilekha.schemas.intent_schema import intentSchema
from vanilekha.schemas.data_extraction import dataExtraction



load_dotenv()

model = init_chat_model(model='openai/gpt-oss-120b', model_provider='groq')

intent_model = model.with_structured_output(intentSchema)

data_extraction_model = model.with_structured_output(dataExtraction)
