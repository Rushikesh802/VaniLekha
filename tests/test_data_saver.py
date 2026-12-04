import unittest
from datetime import date

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from vanilekha.agent import data_saver
from vanilekha.database.connection import Base
from vanilekha.database.models import Customer, WorkRecord
from vanilekha.schemas.data_extraction import dataExtraction


class SaveDataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)
        self.original_session_factory = data_saver.SessionLocal
        data_saver.SessionLocal = self.session_factory

    def tearDown(self) -> None:
        data_saver.SessionLocal = self.original_session_factory
        self.engine.dispose()

    def test_reuses_customer_for_name_and_village_and_adds_work_rows(self) -> None:
        data_saver.save_data(
            {
                "work_data": dataExtraction(
                    farmer_name=" Ramesh Patil ",
                    phone="1234567890",
                    village=" Shivpur ",
                    work_type="rotavator",
                    area_acre=2.5,
                )
            }
        )
        data_saver.save_data(
            {
                "work_data": dataExtraction(
                    farmer_name="ramesh patil",
                    village="shivpur",
                    work_type="cultivator",
                    area_acre=1.5,
                )
            }
        )
        data_saver.save_data(
            {
                "work_data": dataExtraction(
                    farmer_name="Ramesh Patil",
                    village="Another Village",
                    work_type="plough",
                    area_acre=1.0,
                )
            }
        )

        with self.session_factory() as db:
            customers = db.scalars(select(Customer)).all()
            records = db.scalars(select(WorkRecord).order_by(WorkRecord.id)).all()

            self.assertEqual(len(customers), 2)
            self.assertEqual(len(records), 3)
            self.assertEqual(records[0].customer_id, records[1].customer_id)
            self.assertNotEqual(records[0].customer_id, records[2].customer_id)
            first_customer = db.scalar(
                select(Customer).where(Customer.village == "Shivpur")
            )
            self.assertIsNotNone(first_customer)
            self.assertEqual(first_customer.phone, "1234567890")
            self.assertEqual(records[0].work_date, date.today())
            self.assertIsNone(records[0].total_amount)
            self.assertIsNone(records[0].balance)


if __name__ == "__main__":
    unittest.main()
