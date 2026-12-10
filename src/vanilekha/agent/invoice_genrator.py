from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from string import Template
import re
from .state import ChatState

WORK_TYPE_LABELS = {
    "rotavator": "रोटाव्हेटर",
    "cultivator": "कल्टिव्हेटर",
    "plough": "नांगरणी",
    "seeder": "पेरणी यंत्र",
    "nagarti": "नांगरटी",
    "khudwa-cutter": "खुडवा कटर",
    "khudwa_cutter": "खुडवा कटर",
}
MARATHI_MONTHS = (
    "जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून",
    "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर",
)

def _mapping(value: object, field_name: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"Invoice data is missing {field_name}.")
    return value


def _decimal(value: object, field_name: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValueError(f"Invalid {field_name} in invoice data.") from error
    if not result.is_finite():
        raise ValueError(f"Invalid {field_name} in invoice data.")
    return result


def _work_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            try:
                return datetime.fromisoformat(value).date()
            except ValueError as error:
                raise ValueError("Invalid work date in invoice data.") from error
    raise ValueError("Invalid work date in invoice data.")


def _text(value: object) -> str:
    if value is None or value == "":
        return "-"
    return escape(str(value))


def _capitalize_words(value: object) -> object:
    if isinstance(value, str):
        return re.sub(r"\b\w", lambda match: match.group().upper(), value)
    return value


def _capitalize_first(value: object) -> object:
    if isinstance(value, str) and value:
        return value[0].upper() + value[1:]
    return value


def _money(value: Decimal) -> str:
    return f"₹{value:,.2f}"

_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


def _work_type_label(value: str) -> str:
    normalized = value.strip().casefold()
    return WORK_TYPE_LABELS.get(normalized, value)

def _build_invoice_html(
    customer: Mapping[str, object],
    work_records: list[Mapping[str, object]],
    bill_date: date,
    bill_number: str,
) -> str:
    grouped_records: dict[str, list[dict[str, object]]] = {}
    total_area = Decimal("0")

    for record in work_records:
        work_type = record.get("work_type")
        if not isinstance(work_type, str) or not work_type:
            raise ValueError("A work record is missing its work type.")

        area = _decimal(record.get("area_acre"), "acreage")
        amount_value = record.get("total_amount")
        amount = (
            None
            if amount_value is None
            else _decimal(amount_value, "amount")
        )
        rate_value = record.get("rate")
        rate = (
            None
            if rate_value is None
            else _decimal(rate_value, "rate")
        )
        item = {
            "date": _work_date(record.get("work_date")),
            "area": area,
            "amount": amount,
            "rate": rate,
        }
        grouped_records.setdefault(work_type, []).append(item)
        total_area += area

    detail_rows: list[str] = []
    summary_rows: list[str] = []

    row_number = 0
    total_amount = Decimal("0")
    complete_amounts = True

    for work_type, records in grouped_records.items():

        marathi_work_type = _work_type_label(work_type)

        # ----------------------------------
        # Detailed Work Table
        # ----------------------------------

        for index, record in enumerate(records):

            area = record["area"]
            work_day = record["date"]

            assert isinstance(area, Decimal)
            assert isinstance(work_day, date)

            row_class = (
                "row-even" if row_number % 2 == 0 else "row-odd"
            )

            work_cell = (
                f'<th class="work-type" scope="rowgroup" '
                f'rowspan="{len(records)}">'
                f'{_text(marathi_work_type)}</th>'
                if index == 0 else ""
            )

            detail_rows.append(
                f'<tr class="{row_class}">'
                f'{work_cell}'
                f'<td>{work_day:%d-%m-%Y}</td>'
                f'<td class="numeric">{area:.2f}</td>'
                f'</tr>'
            )

            row_number += 1

        category_area = sum(
            (record["area"] for record in records),
            Decimal("0"),
        )

        category_amount = Decimal("0")
        category_complete = True

        for record in records:

            area = record["area"]
            amount = record["amount"]
            rate = record["rate"]

            if amount is None and rate is not None:
                amount = rate * area

            if amount is None:
                category_complete = False
                break

            category_amount += amount

        if category_complete and category_area > 0:

            category_rate = category_amount / category_area

            total_amount += category_amount

            rate_cell = f"{category_rate:,.2f}"
            amount_cell = _money(category_amount)

        else:
            complete_amounts = False
            rate_cell = "-"
            amount_cell = "-"

        summary_class = (
            "row-even"
            if len(summary_rows) % 2 == 0
            else "row-odd"
        )

        summary_rows.append(
            f'<tr class="{summary_class}">'
            f'<td>{_text(marathi_work_type)}</td>'
            f'<td class="numeric">{category_area:.2f}</td>'
            f'<td class="numeric">{rate_cell}</td>'
            f'<td class="numeric">{amount_cell}</td>'
            f'</tr>'
        )

    bill_total_cell = (
        _money(total_amount)
        if complete_amounts
        else "-"
    )

    customer_name = _text(_capitalize_words(customer.get("name")))
    village = _text(_capitalize_first(customer.get("village")))
    phone = _text(customer.get("phone"))
    bill_date_text = (
        f"{bill_date:%d} {MARATHI_MONTHS[bill_date.month - 1]} "
        f"{bill_date:%Y}"
    )

    return Template(
        (_TEMPLATE_DIR / "invoice.html").read_text(encoding="utf-8")
    ).substitute(
        bill_number=bill_number,
        bill_date_text=bill_date_text,
        customer_name=customer_name,
        village=village,
        phone=phone,
        detail_rows="".join(detail_rows),
        summary_rows="".join(summary_rows),
        total_area=f"{total_area:.2f}",
        bill_total_cell=bill_total_cell,
    )


def pdf_genration(state: ChatState) -> dict[str, str]:
    invoice_data = _mapping(state.get("farmer_work_data"), "customer details")
    if invoice_data.get("customer_status") != "found":
        raise ValueError("A confirmed farmer record is required to create an invoice.")

    customers = invoice_data.get("customers")
    if not isinstance(customers, list) or not customers:
        raise ValueError("Invoice data does not contain a farmer.")
    customer = _mapping(customers[0], "farmer details")

    records_value = customer.get("work_records")
    if not isinstance(records_value, list) or not records_value:
        raise ValueError("At least one work record is required to create an invoice.")
    work_records = [
        _mapping(record, "work record") for record in records_value
    ]

    generated_at = datetime.now()
    bill_date = generated_at.date()
    bill_number = f"VL-{generated_at:%Y}-{generated_at:%m%d%H%M%S%f}"
    invoice_html = _build_invoice_html(
        customer,
        work_records,
        bill_date,
        bill_number,
    )
    safe_name = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        str(customer.get("name") or "farmer"),
    ).strip("_") or "farmer"
    output_directory = Path.cwd() / "invoices"
    if output_directory.exists() and not output_directory.is_dir():
        raise NotADirectoryError(
            f"Invoice output path {output_directory} exists but is not a directory. "
            "Rename or remove the conflicting file before generating invoices."
        )
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as error:
        raise RuntimeError(
            "WeasyPrint's GTK/Pango native libraries are required to create PDFs."
        ) from error

    output_directory.mkdir(parents=True, exist_ok=True)
    output_path = output_directory / (
        f"{safe_name}_{generated_at.strftime('%Y%m%d_%H%M%S_%f')}.pdf"
    )

    HTML(string=invoice_html, base_url=str(_TEMPLATE_DIR)).write_pdf(output_path)
    return {
        "response": "Invoice PDF created.",
        "invoice_pdf_path": str(output_path.resolve()),
    }