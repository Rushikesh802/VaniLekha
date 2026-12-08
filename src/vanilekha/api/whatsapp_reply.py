from twilio.twiml.messaging_response import MessagingResponse
from fastapi import APIRouter, Response, Request
from twilio.rest import Client
from dotenv import load_dotenv
import os
from vanilekha.services.chat_service import process_message
from fastapi import APIRouter, Request
from vanilekha.services.chat_service import process_message
load_dotenv()

router = APIRouter()


api_key = os.environ["TWILIO_API_KEY"]
api_secret = os.environ["TWILIO_API_SECRET"]
account_sid = os.environ["TWILIO_ACCOUNT_SID"]
client = Client(api_key, api_secret, account_sid)



@router.post("/reply_whatsapp")
async def reply_whatsapp(request: Request):

    print("\n========== TWILIO WEBHOOK ==========")

    try:
        form = await request.form()

        body = form.get("Body", "")

        chatbot_reply = await process_message(message=body, request=request)

        respose = chatbot_reply['response'][1]['text']


        resp = MessagingResponse()
        resp.message(respose)

        print("Webhook processed successfully")

        return Response(
            content=str(resp),
            media_type="application/xml"
        )

    except Exception as e:
        print("Webhook Error:", str(e))
        raise
