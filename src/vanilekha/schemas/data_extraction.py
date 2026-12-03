from pydantic import BaseModel, Field
from typing import Optional, Literal


class dataExtraction(BaseModel):

    farmer_name: Optional[str] = Field(
        default=None,
        description="Farmer's full name"
    )

    phone: Optional[str] = Field(
        default=None,
        description="Farmer's mobile number"
    )

    village: Optional[str] = Field(
        default=None,
        description="Farmer's village"
    )

    work_type: Optional[Literal[
        "rotavator",
        "cultivator",
        "plough",
        "seeder",
        "nagarti",
        "khudwa-cutter"
    ]] = Field(
        default=None,
        description="Type of agricultural tractor implement used"
    )

    area_acre: Optional[float] = Field(
        default=None,
        gt=0,
        description="Total land area covered in acres"
    )

    notes: Optional[str] = Field(
        default=None,
        description="Additional information"
    )