from pydantic import BaseModel, Field
from typing import Literal

class intentSchema(BaseModel):

    intent: Literal['add_new_work', 'query'] = Field(
      description=(
       "'add_new_work' if the user supplies details of a farmer's work "
    "(type, date, hours, quantity, etc.). 'query' if the user is asking for "
    "information (e.g., a farmer's name, existing records, totals)."
    )
    )
    