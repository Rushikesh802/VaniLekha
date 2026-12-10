from collections.abc import Mapping

from supabase import create_client

from vanilekha.agent.invoice_genrator import generate_invoice_pdf

INVOICE_BUCKET = "invoices"
SIGNED_URL_EXPIRY_SECONDS = 3600


def generate_and_upload_invoice(
    invoice_data: Mapping[str, object],
    supabase_url: str,
    secret_key: str,
) -> str:
    pdf_bytes, filename = generate_invoice_pdf(invoice_data)
    return upload_invoice_and_get_signed_url(
        pdf_bytes,
        filename,
        supabase_url,
        secret_key,
    )


def upload_invoice_and_get_signed_url(
    pdf_bytes: bytes,
    object_path: str,
    supabase_url: str,
    secret_key: str,
) -> str:
    storage = create_client(
        supabase_url,
        secret_key,
    ).storage.from_(INVOICE_BUCKET)
    storage.upload(
        object_path,
        pdf_bytes,
        file_options={
            "content-type": "application/pdf",
            "upsert": "false",
        },
    )

    signed_url_response = storage.create_signed_url(
        object_path,
        SIGNED_URL_EXPIRY_SECONDS,
    )
    signed_url = (
        signed_url_response.get("signedURL")
        or signed_url_response.get("signedUrl")
    )
    if not isinstance(signed_url, str) or not signed_url.startswith("https://"):
        raise RuntimeError("Supabase did not return a valid invoice download URL.")

    return signed_url
