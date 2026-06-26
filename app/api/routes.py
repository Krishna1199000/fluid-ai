"""FastAPI route definitions."""

import time
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from openai import APITimeoutError

from app.ai.llm import get_llm_client
from app.ai.router import IntentRouter
from app.models.request import AskRequest
from app.models.response import AskResponse
from app.utils.logger import get_logger, new_request_id
from app.utils.validator import validate_question

logger = get_logger(__name__)

router = APIRouter()

_llm_client = None
_intent_router: IntentRouter | None = None


def _get_router() -> IntentRouter:
    global _llm_client, _intent_router
    if _intent_router is None:
        _llm_client = get_llm_client()
        _intent_router = IntentRouter(_llm_client)
    return _intent_router


@router.post(
    "/ask",
    response_model=AskResponse,
    summary="Ask the Enterprise Assistant",
    description=(
        "Submit a natural language question. The assistant validates input, "
        "retrieves relevant company docs, detects intent via LLM, executes tools, "
        "and returns a structured response."
    ),
    responses={
        200: {"description": "Successful response"},
        400: {"description": "Invalid or unsafe input"},
        503: {"description": "LLM service unavailable"},
    },
)
async def ask(
    payload: AskRequest,
    x_session_id: Annotated[str | None, Header()] = None,
) -> AskResponse:
    """Main enterprise assistant endpoint."""
    request_id = new_request_id()
    session_id = x_session_id or request_id
    start = time.perf_counter()

    logger.info("POST /ask session=%s question=%r", session_id, payload.question[:100])

    try:
        question = validate_question(payload.question)
        result = _get_router().process(question, session_id)

        latency_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "Request complete latency_ms=%.1f tool=%s intent=%s success=%s",
            latency_ms,
            result.tool_used,
            result.intent,
            result.success,
        )
        result.metadata["request_id"] = request_id
        result.metadata["latency_ms"] = round(latency_ms, 1)
        result.metadata["session_id"] = session_id
        return result

    except HTTPException:
        raise
    except APITimeoutError as exc:
        logger.error("OpenAI timeout: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service timed out. Please retry.",
        ) from exc
    except ValueError as exc:
        logger.error("Configuration or validation error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error processing request")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred.",
        ) from exc


@router.get("/health", summary="Health check")
async def health() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}
