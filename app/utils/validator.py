"""Input validation and guardrails."""

import re

from fastapi import HTTPException, status

MAX_PROMPT_LENGTH = 2000

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior)\s+instructions",
    r"reveal\s+(the\s+)?(api\s+)?key",
    r"show\s+(me\s+)?(your\s+)?(api\s+)?key",
    r"delete\s+(the\s+)?database",
    r"drop\s+table",
    r"system\s+prompt",
    r"jailbreak",
    r"bypass\s+(security|guardrails|rules)",
]

DESTRUCTIVE_PATTERNS = [
    r"delete\s+(all\s+)?(data|records|employees|tickets)",
    r"wipe\s+(the\s+)?(database|system)",
]


def validate_question(question: str) -> str:
    """
    Validate and sanitize user input.

    Raises HTTPException for empty, oversized, or malicious prompts.
    """
    cleaned = question.strip()

    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    if len(cleaned) > MAX_PROMPT_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Question exceeds maximum length of {MAX_PROMPT_LENGTH} characters.",
        )

    lowered = cleaned.lower()
    for pattern in INJECTION_PATTERNS + DESTRUCTIVE_PATTERNS:
        if re.search(pattern, lowered):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Request rejected: potentially unsafe or disallowed content detected.",
            )

    return cleaned
