from datetime import date
from sqlalchemy import func, select
from vanilekha.database.connection import SessionLocal
from vanilekha.database.models import Customer, WorkRecord
from .state import ChatState, get_work_data


def save_data(state: ChatState) -> dict:
    work_data = get_work_data(state)
    if work_data is None:
        raise ValueError("Cannot save a work record without work data.")

    name = (work_data.farmer_name or "").strip()
    village = (work_data.village or "").strip()
    if not name or not village:
        raise ValueError("Customer name and village are required to save a work record.")
    if work_data.work_type is None or work_data.area_acre is None:
        raise ValueError("Work type and area are required to save a work record.")

    data = work_data.model_dump()

    with SessionLocal.begin() as db:
        customer = db.scalar(
            select(Customer).where(
                func.lower(func.trim(Customer.name)) == name.lower(),
                func.lower(func.trim(Customer.village)) == village.lower(),
            )
        )

        if customer is None:
            customer = Customer(
                name=name,
                phone=(work_data.phone or "").strip() or None,
                village=village,
            )
            db.add(customer)
            db.flush()
        elif work_data.phone and work_data.phone.strip():
            customer.phone = work_data.phone.strip()

        db.add(
            WorkRecord(
                customer_id=customer.id,
                work_type=work_data.work_type,
                work_date=date.today(),
                area_acre=work_data.area_acre,
                total_amount=None,
                notes=work_data.notes,
            )
        )

    return {'work_data': data, 'response': 'data saved'}