"""OpenAI-compatible LLM client (OpenAI or OpenRouter)."""

import json
import os
from typing import Any

from openai import APITimeoutError, OpenAI

from app.ai.prompt import SYSTEM_PROMPT, build_user_prompt
from app.utils.logger import get_logger

logger = get_logger(__name__)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-4o-mini"
DEFAULT_TIMEOUT = 30.0


def _resolve_api_config() -> tuple[str, str | None]:
    """Resolve API key and optional base URL for OpenAI or OpenRouter."""
    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "Set OPENROUTER_API_KEY or OPENAI_API_KEY in your .env file."
        )

    base_url = os.getenv("OPENAI_BASE_URL")
    if not base_url and api_key.startswith("sk-or-"):
        base_url = OPENROUTER_BASE_URL

    return api_key, base_url


class LLMClient:
    """Wrapper around OpenAI-compatible chat completions."""

    def __init__(self) -> None:
        api_key, base_url = _resolve_api_config()

        self.model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)
        self.timeout = float(os.getenv("OPENAI_TIMEOUT_SECONDS", DEFAULT_TIMEOUT))

        client_kwargs: dict[str, Any] = {"api_key": api_key, "timeout": self.timeout}
        if base_url:
            client_kwargs["base_url"] = base_url

        self.client = OpenAI(**client_kwargs)
        logger.info("LLM client ready model=%s base_url=%s", self.model, base_url or "openai")

    def detect_intent(
        self,
        question: str,
        rag_context: str,
        conversation_history: list[dict[str, str]],
        last_ticket: dict | None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        """
        Call LLM for structured intent detection.

        Returns (parsed_intent, token_usage).
        """
        user_prompt = build_user_prompt(
            question, rag_context, conversation_history, last_ticket
        )

        logger.info("Calling LLM model=%s", self.model)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
        except APITimeoutError:
            logger.error("LLM request timed out after %ss", self.timeout)
            raise

        raw = response.choices[0].message.content or "{}"
        usage = None
        if response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
            logger.info("Token usage: %s", usage)

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            logger.error("Invalid JSON from LLM: %s", raw[:200])
            raise ValueError(f"LLM returned invalid JSON: {exc}") from exc

        return parsed, usage


def get_llm_client() -> LLMClient:
    """Factory for LLM client."""
    return LLMClient()
