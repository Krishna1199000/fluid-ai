"""Pydantic request models."""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Incoming question payload."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User question for the enterprise assistant",
        examples=["What department does Alice work in?"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"question": "What department does Alice work in?"},
                {"question": "My VPN is not working."},
                {"question": "What is the company's leave policy?"},
            ]
        }
    }
