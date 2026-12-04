from pydantic import BaseModel, Field

class FindCustomer(BaseModel):

    farmer_name: str = Field(
        description="Farmer's full name only; exclude request or action words."
    )

    phone: str | None = Field(
        default=None,
        description="Farmer's mobile number"
    )

    village: str | None = Field(
        default=None,
        description=(
            "Farmer's village name only. Exclude request/action words such as "
            "'bill'; for 'Rushikesh Patil bill Tarhavad', the village is "
            "'Tarhavad'."
        )
    )