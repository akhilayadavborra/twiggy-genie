
from typing import Literal

from pydantic import BaseModel, Field


class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1)
    budget: int | None = Field(default=None, gt=0)
    delivery_address: str | None = None


class EvalTokenResponse(BaseModel):
    token: str
