from sqlalchemy import func, select
from vanilekha.agent.state import ChatState
from vanilekha.database.connection import SessionLocal
from vanilekha.database.models import Customer
from vanilekha.models.chat_model import find_customer_model
from vanilekha.schemas.find_customer import FindCustomer


def invoice_request(state: ChatState):
    farmer_info = find_customer_model.invoke(state["query"])
    invoice_data = data_search(farmer_info)
    if invoice_data['found']:
        pdf_genration(invoice_data)
    return {"farmer_work_data": invoice_data}


def data_search(farmer_info: FindCustomer) -> dict[str, object]:
    name = farmer_info.farmer_name.strip()
    village = (farmer_info.village or "").strip()

    if not name or not village:
        return {
            "found": False,
            "message": "Please provide both the customer name and village to search.",
            "customers": [],
        }

    with SessionLocal() as db:
        customers = db.scalars(
            select(Customer)
            .where(
                func.lower(func.trim(Customer.name)) == name.lower(),
                func.lower(func.trim(Customer.village)) == village.lower(),
            )
            .order_by(Customer.id)
        ).all()

        if not customers:
            return {
                "found": False,
                "message": f"No customer found for {name} in {village}.",
                "customers": [],
            }

        return {
            "found": True,
            "customers": [
                {
                    "id": customer.id,
                    "name": customer.name,
                    "phone": customer.phone,
                    "village": customer.village,
                    "work_records": [
                        {
                            "id": record.id,
                            "work_type": record.work_type,
                            "work_date": record.work_date.isoformat(),
                            "area_acre": str(record.area_acre),
                            "total_amount": (
                                str(record.total_amount)
                                if record.total_amount is not None
                                else None
                            ),
                            "amount_paid": str(record.amount_paid),
                            "balance": (
                                str(record.balance)
                                if record.balance is not None
                                else None
                            ),
                            "notes": record.notes,
                        }
                        for record in sorted(
                            customer.work_records,
                            key=lambda item: (item.work_date, item.id),
                        )
                    ],
                }
                for customer in customers
            ],
        }


def pdf_genration(data):
    pass