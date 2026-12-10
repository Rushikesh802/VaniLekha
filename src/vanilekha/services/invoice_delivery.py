from pathlib import Path
from supabase import create_client

INVOICE_BUCKET = "invoices"
SIGNED_URL_EXPIRY_SECONDS = 3600


def upload_invoice_and_get_signed_url(
    pdf_path: str,
    supabase_url: str,
    secret_key: str,
) -> str:
    local_path = Path(pdf_path)
    if not local_path.is_file():
        raise FileNotFoundError(f"Invoice PDF does not exist: {local_path}")

    storage = create_client(
        supabase_url,
        secret_key,
    ).storage.from_(INVOICE_BUCKET)
    object_path = local_path.name

    with local_path.open("rb") as invoice_file:
        storage.upload(
            object_path,
            invoice_file,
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
