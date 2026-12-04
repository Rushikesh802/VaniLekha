from pydantic import BaseModel, Field

class FindCustomer(BaseModel):

    farmer_name: str = Field(
        description="Farmer's full name"
    )

    phone: str | None = Field(
        default=None,
        description="Farmer's mobile number"
    )

    village: str | None = Field(
        default=None,
        description="Farmer's village"
    )