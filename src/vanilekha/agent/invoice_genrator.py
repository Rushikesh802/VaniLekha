from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
import re

from .state import ChatState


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


def _money(value: Decimal) -> str:
    return f"₹{value:,.2f}"

WORK_TYPE_LABELS = {
    "cultivator": "कल्टिव्हेटर",
    "rotavator": "रोटाव्हेटर",
    "khudwa-cutter": "खुडवा कटर",
    "khudwa_cutter": "खुडवा कटर",
}


def _work_type_label(value: str) -> str:
    normalized = value.strip().casefold()
    return WORK_TYPE_LABELS.get(normalized, value)

def _build_invoice_html(
    customer: Mapping[str, object],
    work_records: list[Mapping[str, object]],
    bill_date: date,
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
    customer_name = _text(customer.get("name"))
    village = _text(customer.get("village"))
    phone = _text(customer.get("phone"))
    bill_date_text = bill_date.strftime("%d-%m-%Y")

    return f"""<!DOCTYPE html>
<html lang="mr">
<head>
  <meta charset="utf-8">
  <style>
    @page {{
      size: A4 portrait;
      margin: 14mm 14mm 29mm;
    }}
    @font-face {{
      font-family: "VaniLekhaDevanagari";
      src: local("Nirmala UI"), local("Nirmala");
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      color: #294C35;
      background: #F7F5EC;
      font-family: "VaniLekhaDevanagari", "Nirmala UI", "Mangal",
                   "Noto Sans Devanagari", sans-serif;
      font-size: 10pt;
      line-height: 1.45;
    }}
    .invoice-header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin: -14mm -14mm 8mm;
      padding: 11mm 14mm 9mm;
      color: #F7F5EC;
      background: #294C35;
    }}
    .brand-line {{ display: flex; align-items: center; gap: 2.5mm; }}
    .sprout {{ width: 8mm; height: 8mm; flex: none; }}
    .brand-name {{ font-size: 19pt; font-weight: 700; letter-spacing: .2pt; }}
    .brand-subtitle {{
      margin-top: 1mm;
      color: #E4E8D7;
      font-size: 7pt;
      letter-spacing: 1.1pt;
    }}
    .invoice-title {{
      margin: 6mm 0 0;
      font-size: 19pt;
      font-weight: 700;
      line-height: 1.25;
    }}
    .invoice-subtitle {{ margin-top: 1mm; color: #E4E8D7; font-size: 10pt; }}
    .bill-date {{ padding-top: 2mm; text-align: right; white-space: nowrap; }}
    .bill-date-label {{ color: #E4E8D7; font-size: 9pt; }}
    .bill-date-value {{ margin-top: 1mm; font-size: 11pt; font-weight: 700; }}
    .section {{ margin-bottom: 6mm; }}
    .section-title {{
      margin: 0 0 2.5mm;
      color: #52623C;
      font-size: 12pt;
      font-weight: 700;
    }}
    .farmer-card {{
      overflow: hidden;
      border: .35mm solid #D2D9C6;
      border-radius: 3mm;
      background: #E4E8D7;
    }}
    .farmer-name {{
      padding: 3mm 4mm;
      color: #294C35;
      font-size: 15pt;
      font-weight: 700;
    }}
    .farmer-name-label {{
      display: block;
      margin-bottom: .5mm;
      color: #795334;
      font-size: 8pt;
      font-weight: 400;
    }}
    .farmer-details {{
      display: flex;
      border-top: .25mm solid #CFD6C1;
      background: #F7F5EC;
    }}
    .farmer-detail {{ width: 50%; padding: 2.5mm 4mm; }}
    .farmer-detail + .farmer-detail {{ border-left: .25mm solid #D2D9C6; }}
    .detail-label {{ display: block; color: #795334; font-size: 8pt; }}
    .detail-value {{ display: block; margin-top: .5mm; font-weight: 600; }}
    /* Detailed table can continue onto another page */
    .work-table {{ break-inside: auto; }}

    /* Keep individual work rows together */
    .work-table tr {{
      break-inside: avoid;
      page-break-inside: avoid;
    }}

    /* Keep summary independent from detailed table */
    .summary-table {{ break-inside: auto; }}

    /* Keep category summary rows together */
    .summary-table tbody tr,
    .summary-table tfoot tr {{ break-inside: avoid; }}

    /* Repeat headings on additional pages */
    .work-table thead,
    .summary-table thead {{ display: table-header-group; }}

    /* Common table styles */
    table {{
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
      font-size: 9.5pt;
    }}

    thead {{ display: table-header-group; }}

    tr {{
      break-inside: avoid;
      page-break-inside: avoid;
    }}

    th,
    td {{
      padding: 2.5mm 3mm;
      border: .25mm solid #D6D9CC;
      vertical-align: middle;
      overflow-wrap: anywhere;
    }}

    /* All column headings */
    thead th {{
      text-align: center !important;
      vertical-align: middle;
      font-size: 9.5pt;
      font-weight: 700;
      color: #F7F5EC;
      background: #52623C;
    }}

    /* Detailed table */
    .work-table th:first-child,
    .work-table th:nth-child(2),
    .work-table th:nth-child(3) {{ text-align: center; }}

    .work-table th:first-child {{ width: 40%; }}
    .work-table th:nth-child(2) {{ width: 35%; }}
    .work-table th:nth-child(3) {{ width: 25%; }}

    /* Merged category cells */
    .work-type {{
      text-align: center;
      vertical-align: middle;
      font-weight: 700;
      color: #294C35;
      background: #E4E8D7 !important;
    }}

    /* Summary table */
    .summary-table th:first-child {{ width: 34%; }}
    .summary-table th:nth-child(2) {{ width: 18%; }}
    .summary-table th:nth-child(3) {{ width: 22%; }}
    .summary-table th:nth-child(4) {{ width: 26%; }}

    .summary-table thead th {{
      background: #795334;
      text-align: center !important;
    }}

    /* Numeric columns */
    .numeric {{ text-align: right; white-space: nowrap; }}

    /* Alternating rows */
    .row-even td,
    .row-even th {{ background: #E8EBDD; }}

    .row-odd td,
    .row-odd th {{ background: #F7F5EC; }}

    /* Total acreage row */
    .summary-table tfoot th,
    .summary-table tfoot td {{
      color: #294C35;
      background: #E4E8D7;
      font-weight: 700;
    }}

    /* Total bill amount */
    .invoice-total-grid {{
      display: grid;
      grid-template-columns: 34% 18% 22% 26%;
      margin-top: 2mm;
    }}

    .invoice-total {{
      grid-column: 4;
      padding: 2.5mm 3mm;
      border-radius: 2mm;
      background: #DCE4D1;
      text-align: right;
    }}
    .invoice-total-label {{ display: block; font-size: 9pt; }}
    .invoice-total-value {{
      display: block;
      margin-top: 1mm;
      color: #294C35;
      font-size: 17pt;
      font-weight: 700;
      line-height: 1.2;
    }}
    .page-footer {{
      position: fixed;
      right: -14mm;
      bottom: -25mm;
      left: -14mm;
      text-align: center;
    }}
    .footer-top {{
      display: flex;
      justify-content: space-between;
      padding: 0 14mm 2mm;
      color: #52623C;
      font-size: 8.5pt;
      font-weight: 600;
    }}
    .footer-strip {{
      padding: 2.5mm 14mm;
      color: #F7F5EC;
      background: #294C35;
      font-size: 7.5pt;
      font-weight: 600;
      letter-spacing: .8pt;
    }}
  </style>
</head>
<body>
  <header class="invoice-header">
    <div>
      <div class="brand-line">
        <svg class="sprout" viewBox="0 0 48 48" aria-hidden="true">
          <path d="M24 42V23M24 29C13 29 7 23 7 12c11 0 17 6 17 17ZM24 23C24 12 30 6 41 6c0 11-6 17-17 17Z"
                fill="none" stroke="#E4E8D7" stroke-linecap="round"
                stroke-linejoin="round" stroke-width="3"/>
        </svg>
        <span class="brand-name">VaniLekha</span>
      </div>
      <div class="brand-subtitle">AGRICULTURAL WORK MANAGEMENT</div>
      <h1 class="invoice-title">शेतकरी कामाचा हिशोब</h1>
      <div class="invoice-subtitle">शेतीकामाचा तपशील आणि बिल</div>
    </div>
    <div class="bill-date">
      <div class="bill-date-label">दिनांक</div>
      <div class="bill-date-value">{bill_date_text}</div>
    </div>
  </header>

  <section class="section">
    <h2 class="section-title">शेतकरी माहिती</h2>
    <div class="farmer-card">
      <div class="farmer-name">
        <span class="farmer-name-label">शेतकऱ्याचे नाव</span>
        {customer_name}
      </div>
      <div class="farmer-details">
        <div class="farmer-detail">
          <span class="detail-label">गाव</span>
          <span class="detail-value">{village}</span>
        </div>
        <div class="farmer-detail">
          <span class="detail-label">मोबाईल नंबर</span>
          <span class="detail-value">{phone}</span>
        </div>
      </div>
    </div>
  </section>

  <section class="section">
    <h2 class="section-title">कामाचा तपशील</h2>
    <table class="work-table">
      <thead><tr><th>कामाचा प्रकार</th><th>दिनांक</th>
        <th class="numeric">एकर</th></tr></thead>
      {"".join(detail_rows)}
    </table>
  </section>

  <section class="section">
    <h2 class="section-title">कामाच्या प्रकारानुसार एकूण हिशोब</h2>
    <table class="summary-table">
      <thead><tr><th>कामाचा प्रकार</th><th class="numeric">एकर</th>
        <th class="numeric">दर (₹)</th><th class="numeric">रक्कम (₹)</th></tr></thead>
      <tbody>{"".join(summary_rows)}</tbody>
      <tfoot><tr><th>एकूण</th>
        <td class="numeric">{total_area:.2f} एकर</td><td></td><td></td></tr></tfoot>
    </table>
    <div class="invoice-total-grid">
      <div class="invoice-total">
        <span class="invoice-total-label">एकूण बिल रक्कम</span>
        <span class="invoice-total-value">{bill_total_cell}</span>
      </div>
    </div>
  </section>

  <footer class="page-footer">
    <div class="footer-top"><span>Generated by VaniLekha</span>
      <span>धन्यवाद!</span></div>
    <div class="footer-strip">SMART FARM WORK RECORDS • SIMPLE BILLING.</div>
  </footer>
</body>
</html>"""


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

    bill_date = date.today()
    invoice_html = _build_invoice_html(customer, work_records, bill_date)
    safe_name = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        str(customer.get("name") or "farmer"),
    ).strip("_") or "farmer"
    output_directory = Path.cwd() / "invoices"
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as error:
        raise RuntimeError(
            "WeasyPrint's GTK/Pango native libraries are required to create PDFs."
        ) from error

    output_directory.mkdir(parents=True, exist_ok=True)
    output_path = output_directory / (
        f"{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.pdf"
    )

    HTML(string=invoice_html, base_url=str(Path.cwd())).write_pdf(output_path)
    return {"response": f"Invoice PDF created: {output_path.resolve()}"}
