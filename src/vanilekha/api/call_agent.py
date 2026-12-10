import asyncio
from collections.abc import Mapping

from vanilekha.services.chat_service import process_message
from vanilekha.services.invoice_delivery import generate_and_upload_invoice
from fastapi import APIRouter, Request

router = APIRouter()


@router.post('/call_agent')
async def call_agent(request: Request, query: str, thread_id: str = "14"):
    response = await process_message(
        message=query,
        request=request,
        thread_id=thread_id,
    )
    if response.get("invoice_confirmed") is True:
        invoice_data = response.get("farmer_work_data")
        if not isinstance(invoice_data, Mapping):
            raise ValueError(
                "Confirmed invoice response is missing its customer data."
            )

        settings = request.app.state.settings
        if not settings.supabase_url or not settings.supabase_secret_key:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_SECRET_KEY are required "
                "to save invoice PDFs."
            )

        response["invoice_pdf_url"] = await asyncio.to_thread(
            generate_and_upload_invoice,
            invoice_data,
            settings.supabase_url,
            settings.supabase_secret_key.get_secret_value(),
        )
    return response