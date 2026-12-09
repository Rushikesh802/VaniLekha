from sqlalchemy import func, select
from langgraph.graph import END
from vanilekha.agent.state import ChatState
from vanilekha.database.connection import SessionLocal
from vanilekha.database.models import Customer
from vanilekha.models.chat_model import find_customer_model
from vanilekha.schemas.find_customer import FindCustomer
from langgraph.types import Command, interrupt
from .invoice_genrator import pdf_genration
from typing import Literal


def invoice_request(state: ChatState):
    farmer_info = find_customer_model.invoke(state["query"])
    invoice_data = data_search(farmer_info)

    return {
        "farmer_work_data": invoice_data,
        "customer_status": invoice_data["customer_status"],
    }

def data_search(farmer_info: FindCustomer) -> dict[str, object]:
    name = (farmer_info.farmer_name or "").strip()
    village = (farmer_info.village or "").strip()

    if not name or not village:
        return {
            "customer_status": "not_found",
            "message": "Please provide customer name and village.",
            "customers": [],
        }

    with SessionLocal() as db:
        stmt = (
            select(Customer)
            .where(
                func.lower(func.trim(Customer.name)) == name.lower(),
                func.lower(func.trim(Customer.village)) == village.lower(),
            )
            .order_by(Customer.id)
        )

        customers = db.scalars(stmt).all()

        if not customers:
            return {
                "customer_status": "not_found",
                "message": f"No customer found for {name} in {village}.",
                "customers": [],
            }

        if len(customers) > 1:
            return {
                "customer_status": "ambiguous",
                "message": "Multiple customers found.",
                "customers": [
                    {
                        "id": c.id,
                        "name": c.name,
                        "phone": c.phone,
                        "village": c.village,
                    }
                    for c in customers
                ],
            }

        customer = customers[0]

        # Load records only for the selected customer
        db.refresh(customer, attribute_names=["work_records"])

        work_records = sorted(
            customer.work_records,
            key=lambda r: (r.work_date, r.id),
        )

        return {
            "customer_status": "found",
            "customers": [{
                "id": customer.id,
                "name": customer.name,
                "phone": customer.phone,
                "village": customer.village,
                "work_records": [
                    {
                        "id": r.id,
                        "work_type": r.work_type,
                        "work_date": r.work_date.isoformat(),
                        "area_acre": str(r.area_acre),
                        "total_amount": (
                            str(r.total_amount)
                            if r.total_amount is not None else None
                        ),
                        "amount_paid": str(r.amount_paid),
                        "balance": (
                            str(r.balance)
                            if r.balance is not None else None
                        ),
                        "notes": r.notes,
                    }
                    for r in work_records
                ],
            }],
        }


def confirm_invoice(state: ChatState) -> Command:

    invoice_data = state["farmer_work_data"]

    if invoice_data["customer_status"] != "found":
        return Command(
            update={
                "response": str(
                    invoice_data.get(
                        "message",
                        "I couldn't find a unique customer for that invoice.",
                    )
                )
            },
            goto=END,
        )

    farmer = invoice_data["customers"][0]
    if not farmer["work_records"]:
        return Command(
            update={
                "response": (
                    f"No work records found for {farmer['name']} "
                    f"in {farmer['village']}."
                )
            },
            goto=END,
        )

    confirmation = interrupt({
        "type": "invoice_confirmation",
        "message": f"{farmer['name']} या शेतकऱ्याचे बिल PDF तयार करू का?",
        "customer": {
            "name": farmer["name"],
            "village": farmer["village"],
            "phone": farmer["phone"],
        },
        "total_records": len(farmer["work_records"]),
        "action": ["approve", "reject"]
    })

    action = confirmation.get("action")

    if action == "approve":
        return Command(
            update={"invoice_confirmed": True},
            goto="pdf_genration"
        )

    return Command(
        update={"invoice_confirmed": False},
        goto=END
    )

