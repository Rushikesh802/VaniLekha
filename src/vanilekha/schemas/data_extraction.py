from pydantic import BaseModel, Field
from typing import Optional, Literal


class dataExtraction(BaseModel):
    name: str = Field(description="Farmer's full name")
    phone: Optional[str] = Field(
        default=None,
        description="Farmer's mobile number"
    )
    village: str = Field(description="Farmer's village")

    work_type: Literal["rotavator","cultivator","plough","seeder", "nagarti", 'khudwa-cutter' ] = Field(
        description=(
            "Type of agricultural tractor implement used for the work, "
            "e.g. rotavator, cultivator, plough, seeder, nagarti, khudwa, cutter."
        )
    )
    area_acre: float = Field(
        gt=0,
        description="Total land area covered in acres"
    )
    notes: Optional[str] = Field(
        default=None,
        description="Additional information"
    )