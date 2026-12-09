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

import time
import logging
from collections.abc import Mapping

logger = logging.getLogger(__name__)


def _text_content(value: object) -> str | None:
    if isinstance(value, str):
        return value or None

    if isinstance(value, Mapping):
        text = value.get("text")
        if isinstance(text, str) and text:
            return text
        content = value.get("content")
        if content is not None:
            return _text_content(content)

    if isinstance(value, (tuple, list)):
        text_parts = [
            text
            for item in value
            if (text := _text_content(item)) is not None
        ]
        return "\n".join(text_parts) or None

    content = getattr(value, "content", None)
    if content is not None and content is not value:
        return _text_content(content)
    return None


def _response_text(agent_response: dict[str, object]) -> str:
    response = _text_content(agent_response.get("response"))
    if response:
        if response == "data saved":
            return "Work record saved successfully."
        return response

    if agent_response.get("confirmation_status") == "rejected":
        return "Okay, I won't save this work record."

    if agent_response.get("invoice_confirmed") is False:
        return "Okay, I cancelled the invoice request."

    interrupts = agent_response.get("__interrupt__")
    if interrupts is not None:
        interrupt = (
            interrupts[0]
            if isinstance(interrupts, (tuple, list)) and interrupts
            else interrupts
        )
        interrupt_value = (
            interrupt.get("value", interrupt)
            if isinstance(interrupt, Mapping)
            else getattr(interrupt, "value", None)
        )
        if isinstance(interrupt_value, Mapping):
            interrupt_type = interrupt_value.get("type")
            message = interrupt_value.get("message")

            if interrupt_type == "missing-fields":
                labels = {
                    "farmer_name": "farmer name",
                    "work_type": "work type",
                    "area": "area in acres",
                    "village": "village",
                }
                fields = interrupt_value.get("missing_fields")
                if isinstance(fields, list):
                    missing = [
                        labels[field]
                        for field in fields
                        if isinstance(field, str) and field in labels
                    ]
                    if missing:
                        return (
                            "I still need: "
                            f"{', '.join(missing)}. Please send those details."
                        )

            if interrupt_type == "confirmation-required":
                data = interrupt_value.get("data")
                if isinstance(data, Mapping):
                    details = ", ".join(
                        f"{label}: {data[key]}"
                        for key, label in (
                            ("farmer_name", "Farmer"),
                            ("work_type", "Work"),
                            ("area_acre", "Area (acres)"),
                            ("village", "Village"),
                        )
                        if data.get(key) not in (None, "")
                    )
                    if details:
                        message = f"{message or 'Please confirm this work record.'} {details}."
                return (
                    f"{message or 'Please confirm this work record.'} "
                    "Reply APPROVE, EDIT, or REJECT."
                )

            if interrupt_type == "invoice_confirmation":
                return (
                    f"{message or 'Should I create this invoice?'} "
                    "Reply APPROVE or REJECT."
                )

            if isinstance(message, str) and message:
                return message

    keys = sorted(str(key) for key in agent_response)
    value_types = {
        str(key): type(value).__name__
        for key, value in agent_response.items()
    }
    logger.error(
        "Unsupported agent response for WhatsApp: keys=%s, value_types=%s",
        keys,
        value_types,
    )
    raise ValueError(
        "Agent returned no WhatsApp response or supported interrupt "
        f"(state keys: {', '.join(keys)})."
    )


@router.post("/reply_whatsapp")
async def reply_whatsapp(request: Request):

    start = time.perf_counter()
    form = await request.form()

    message_sid = form.get("MessageSid")
    body = form.get("Body", "")

    logger.info("Incoming WhatsApp: %s", message_sid)

    try:
        agent_response = await process_message(
            message=body,
            request=request,
            thread_id=form.get("From"),
        )

        response_text = _response_text(agent_response)

        resp = MessagingResponse()
        resp.message(response_text)

        logger.info(
            "Webhook completed: SID=%s, Duration=%.2fs",
            message_sid,
            time.perf_counter() - start
        )

        return Response(
            content=str(resp),
            media_type="application/xml"
        )

    except Exception:
        logger.exception("Webhook failed: SID=%s", message_sid)
        raise
