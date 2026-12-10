from twilio.twiml.messaging_response import MessagingResponse
from fastapi import APIRouter, Response, Request
from twilio.rest import Client
from dotenv import load_dotenv
import asyncio
import json
import os
from vanilekha.services.chat_service import process_message
from vanilekha.services.invoice_delivery import (
    upload_invoice_and_get_signed_url,
)
from vanilekha.agent.invoice_genrator import WORK_TYPE_LABELS
import time
import logging
from collections.abc import Mapping

load_dotenv()

router = APIRouter()


api_key = os.environ["TWILIO_API_KEY"]
api_secret = os.environ["TWILIO_API_SECRET"]
account_sid = os.environ["TWILIO_ACCOUNT_SID"]
client = Client(api_key, api_secret, account_sid)


logger = logging.getLogger(__name__)


async def send_interactive_message(
    to: str,
    sender: str,
    content_sid: str,
    variables: dict | None = None,
):
    kwargs = {
        "from_": sender,
        "to": to,
        "content_sid": content_sid,
    }

    if variables:
        kwargs["content_variables"] = json.dumps(
            variables,
            ensure_ascii=False
        )

    return await asyncio.to_thread(
        client.messages.create,
        **kwargs
    )


def get_interrupt(agent_response):
    interrupts = agent_response.get("__interrupt__")

    if not interrupts:
        return None

    interrupt = (
        interrupts[0]
        if isinstance(interrupts, (tuple, list))
        else interrupts
    )

    if isinstance(interrupt, Mapping):
        return interrupt.get("value", interrupt)
    return getattr(interrupt, "value", None)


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

    interrupt_value = get_interrupt(agent_response)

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
    body = form.get("ButtonPayload") or form.get("Body", "")

    logger.info("Incoming WhatsApp: %s", message_sid)

    try:
        agent_response = await process_message(
            message=body,
            request=request,
            thread_id=form.get("From"),
        )

        interrupt = get_interrupt(agent_response)

        if interrupt:
            interrupt_type = interrupt.get("type")

            if interrupt_type in {
                "confirmation-required",
                "invoice_confirmation",
            }:
                recipient = form.get("From")
                sender = form.get("To")
                if not isinstance(recipient, str) or not recipient:
                    raise ValueError("WhatsApp webhook is missing the From number.")
                if not isinstance(sender, str) or not sender:
                    raise ValueError("WhatsApp webhook is missing the To number.")

            if interrupt_type == "confirmation-required":
                data = interrupt["data"]

                await send_interactive_message(
                    to=recipient,
                    sender=sender,
                    content_sid=os.environ[
                        "TWILIO_WORK_CONFIRMATION_SID"
                    ],
                    variables={
                        "1": str(data["farmer_name"]),
                        "2": WORK_TYPE_LABELS.get(
                            data["work_type"],
                            data["work_type"]
                        ),
                        "3": str(data["area_acre"]),
                        "4": str(data["village"]),
                    }
                )

                return Response(
                    content=str(MessagingResponse()),
                    media_type="application/xml"
                )

            elif interrupt_type == "invoice_confirmation":

                customer = interrupt["customer"]

                await send_interactive_message(
                    to=recipient,
                    sender=sender,
                    content_sid=os.environ[
                        "TWILIO_INVOICE_CONFIRMATION_SID"
                    ],
                    variables={
                        "1": str(customer["name"]),
                        "2": str(customer["village"]),
                        "3": str(interrupt["total_records"]),
                    }
                )

                return Response(
                    content=str(MessagingResponse()),
                    media_type="application/xml"
                )
        if agent_response.get("invoice_confirmed") is True:
            pdf_path = agent_response.get("invoice_pdf_path")
            if not isinstance(pdf_path, str) or not pdf_path:
                raise ValueError(
                    "Confirmed invoice response is missing its generated PDF path."
                )

            invoice_data = agent_response.get("farmer_work_data")
            customers = (
                invoice_data.get("customers")
                if isinstance(invoice_data, Mapping)
                else None
            )
            farmer = (
                customers[0]
                if isinstance(customers, list) and customers
                else None
            )
            farmer_name = (
                farmer.get("name")
                if isinstance(farmer, Mapping)
                else None
            )
            if not isinstance(farmer_name, str) or not farmer_name.strip():
                raise ValueError(
                    "Confirmed invoice response is missing its farmer name."
                )
            farmer_name = farmer_name.strip()

            sender = form.get("From")
            if not isinstance(sender, str) or not sender:
                raise ValueError("WhatsApp webhook is missing the From number.")

            settings = request.app.state.settings
            if not settings.supabase_url or not settings.supabase_secret_key:
                raise RuntimeError(
                    "SUPABASE_URL and SUPABASE_SECRET_KEY are required "
                    "to send invoice PDFs."
                )

            signed_url = await asyncio.to_thread(
                upload_invoice_and_get_signed_url,
                pdf_path,
                settings.supabase_url,
                settings.supabase_secret_key.get_secret_value(),
            )
            await asyncio.to_thread(
                client.messages.create,
                from_=os.getenv("TWILIO_WHATSAPP_NUMBER"),
                to=sender,
                media_url=[signed_url],
            )
            response_text = (
                f"पप्पा, {farmer_name} यांचं बिल तयार आहे! 😊\n"
                "📄 बिलाची PDF पाठवली आहे.\n\n"
                "आणखी कोणाचं बिल बनवायचं का?"
            )
        else:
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
