import asyncio
import json
import logging
import os
import time
from collections.abc import Mapping

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Request, Response
from twilio.rest import Client
from twilio.twiml.messaging_response import MessagingResponse

from vanilekha.agent.invoice_genrator import WORK_TYPE_LABELS
from vanilekha.services.chat_service import process_message
from vanilekha.services.invoice_delivery import generate_and_upload_invoice

load_dotenv()

router = APIRouter()
logger = logging.getLogger(__name__)
client = Client(
    os.environ["TWILIO_API_KEY"],
    os.environ["TWILIO_API_SECRET"],
    os.environ["TWILIO_ACCOUNT_SID"],
)

FIELD_LABELS = {
    "farmer_name": "शेतकऱ्याचे नाव",
    "work_type": "कामाचा प्रकार",
    "area": "एकरातील क्षेत्र",
    "village": "गाव",
}


async def send(to: str, sender: str, **message):
    await asyncio.to_thread(client.messages.create, to=to, from_=sender, **message)


async def send_template(to: str, sender: str, sid_env: str, *values):
    variables = {str(i): str(value) for i, value in enumerate(values, 1)}
    await send(
        to,
        sender,
        content_sid=os.environ[sid_env],
        content_variables=json.dumps(variables, ensure_ascii=False),
    )


def get_interrupt(state: Mapping) -> Mapping | None:
    item = state.get("__interrupt__")
    if isinstance(item, (list, tuple)):
        item = item[0] if item else None
    if not item:
        return None
    value = (
        item.get("value", item)
        if isinstance(item, Mapping)
        else getattr(item, "value", None)
    )
    if isinstance(value, str):
        return {"message": value}
    return value if isinstance(value, Mapping) else None


def text_of(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return "\n".join(filter(None, map(text_of, value)))
    if isinstance(value, Mapping):
        text = value.get("text")
        return text if isinstance(text, str) and text else text_of(value.get("content"))
    return text_of(value.content) if hasattr(value, "content") else ""


def state_text(state: Mapping) -> str | None:
    text = text_of(state.get("response"))
    if text == "data saved":
        return "शेतमजुरीची नोंद यशस्वीरीत्या जतन झाली."
    if text:
        return text
    if state.get("confirmation_status") == "rejected":
        return "ठीक आहे, मी ही शेतमजुरीची नोंद जतन करणार नाही."
    if state.get("invoice_confirmed") is False:
        return "ठीक आहे, मी बिलाची विनंती रद्द केली."
    return None


async def send_invoice(request: Request, state: Mapping, to: str, sender: str) -> str:
    data = state.get("farmer_work_data")
    try:
        name = data["customers"][0]["name"].strip()
    except (KeyError, IndexError, TypeError, AttributeError):
        name = ""
    if not name:
        raise ValueError("Confirmed invoice response is missing its farmer name.")

    settings = request.app.state.settings
    if not settings.supabase_url or not settings.supabase_secret_key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SECRET_KEY are required.")

    url = await asyncio.to_thread(
        generate_and_upload_invoice,
        data,
        settings.supabase_url,
        settings.supabase_secret_key.get_secret_value(),
    )
    await send(to, sender, media_url=[url])
    return (
        f"पप्पा, {name} यांचं बिल तयार आहे! 😊\n"
        "📄 बिलाची PDF पाठवली आहे.\n\n"
        "आणखी कोणाचं बिल बनवायचं का?"
    )


async def handle_message(request: Request, body: str, user: str, bot: str):
    state = await process_message(message=body, request=request, thread_id=user)
    interrupt = get_interrupt(state)

    if interrupt:
        kind = interrupt.get("type")

        if kind == "confirmation-required":
            data = interrupt["data"]
            await send_template(
                user,
                bot,
                "TWILIO_WORK_CONFIRMATION_SID",
                data["farmer_name"],
                WORK_TYPE_LABELS.get(data["work_type"], data["work_type"]),
                data["area_acre"],
                data["village"],
            )
            return

        if kind == "invoice_confirmation":
            customer = interrupt["customer"]
            await send_template(
                user,
                bot,
                "TWILIO_INVOICE_CONFIRMATION_SID",
                customer["name"],
                customer["village"],
                interrupt["total_records"],
            )
            return

        text = interrupt.get("message")
        if kind == "missing-fields":
            fields = interrupt.get("missing_fields") or []
            missing = [FIELD_LABELS[f] for f in fields if f in FIELD_LABELS]
            if missing:
                text = f"अजून पुढील माहिती आवश्यक आहे: {', '.join(missing)}. कृपया ती पाठवा."

    elif state.get("invoice_confirmed") is True:
        text = await send_invoice(request, state, user, bot)

    else:
        text = state_text(state)

    if not isinstance(text, str) or not text:
        raise ValueError(f"No WhatsApp reply for state keys: {sorted(map(str, state))}")
    await send(user, bot, body=text)


async def process_in_background(
    request: Request, body: str, user: str, bot: str, sid: str
):
    start = time.perf_counter()
    try:
        await handle_message(request, body, user, bot)
        logger.info("Done: SID=%s, %.2fs", sid, time.perf_counter() - start)
    except Exception:
        logger.exception("Webhook failed: SID=%s", sid)
        await send(user, bot, body="पप्पा, काहीतरी अडचण आली आहे. 🙏")


@router.post("/reply_whatsapp")
async def reply_whatsapp(request: Request, tasks: BackgroundTasks):
    form = await request.form()
    user, bot, sid = form.get("From"), form.get("To"), form.get("MessageSid")
    if not user or not bot:
        raise ValueError("WhatsApp webhook is missing the From or To number.")

    logger.info("Incoming WhatsApp: %s", sid)
    body = form.get("ButtonPayload") or form.get("Body", "")
    tasks.add_task(process_in_background, request, body, user, bot, sid)

    # Empty TwiML right away; the real reply goes out through the REST API.
    return Response(str(MessagingResponse()), media_type="application/xml")