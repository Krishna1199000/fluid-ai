"""Pydantic response models."""

from typing import Any

from pydantic import BaseModel, Field


class AskResponse(BaseModel):
    """Structured assistant response."""

    answer: str = Field(..., description="Natural language answer for the user")
    intent: str = Field(..., description="Detected user intent")
    tool_used: str = Field(..., description="Tool executed to fulfill the request")
    success: bool = Field(..., description="Whether the operation succeeded")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional context such as ticket IDs or employee data",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "answer": "Alice works in the HR department.",
                    "intent": "get_employee",
                    "tool_used": "get_employee",
                    "success": True,
                    "metadata": {
                        "employee": {
                            "name": "Alice",
                            "department": "HR",
                            "manager": "John",
                        }
                    },
                }
            ]
        }
    }
