"""Anthropic Claude client wrapper for running vendor spend prompts."""

import logging
import os
import time
from typing import Any

import pandas as pd

from vsp.config import DEFAULT_MAX_TOKENS, DEFAULT_MODEL, MAX_PROMPT_ROWS, PROMPTS
from vsp.data import df_to_summary_csv
from vsp.logging_utils import get_logger, log_event

try:
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None  # type: ignore[assignment]

logger = get_logger("vsp.ai_client")


def get_default_api_key() -> str:
    """Read API key from environment if configured."""
    return os.getenv("ANTHROPIC_API_KEY", "").strip()


def get_default_model() -> str:
    """Read model override from VSP_MODEL env var if set."""
    return os.getenv("VSP_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_default_max_tokens() -> int:
    """Read max token override from VSP_MAX_TOKENS env var if set."""
    raw = os.getenv("VSP_MAX_TOKENS", str(DEFAULT_MAX_TOKENS))
    try:
        parsed = int(raw)
        return parsed if parsed > 0 else DEFAULT_MAX_TOKENS
    except ValueError:
        return DEFAULT_MAX_TOKENS


def build_prompt(prompt_key: str, df: pd.DataFrame, max_rows: int = MAX_PROMPT_ROWS) -> str:
    """Build a populated prompt string for a given prompt key and DataFrame."""
    if prompt_key not in PROMPTS:
        raise KeyError(f"Unknown prompt key: {prompt_key}")
    spec = PROMPTS[prompt_key]
    data_csv = df_to_summary_csv(df, max_rows=max_rows)
    return spec.template.format(data=data_csv)


def run_spend_analysis(
    prompt_key: str,
    df: pd.DataFrame,
    api_key: str,
    *,
    model: str | None = None,
    max_tokens: int | None = None,
    client: Any | None = None,
) -> str:
    """Execute a spend analysis prompt via Anthropic Messages API and return text."""
    resolved_key = (api_key or "").strip() or get_default_api_key()
    if not resolved_key:
        log_event(logger, logging.WARNING, "ai.missing_api_key", prompt_key=prompt_key)
        return "⚠️ Please enter an Anthropic API key before running AI analysis."

    resolved_model = model or get_default_model()
    resolved_max_tokens = max_tokens or get_default_max_tokens()
    full_prompt = build_prompt(prompt_key, df)

    if client is not None:
        sdk_client = client
    elif anthropic is not None:
        sdk_client = anthropic.Anthropic(api_key=resolved_key)
    else:
        log_event(logger, logging.ERROR, "ai.sdk_unavailable", prompt_key=prompt_key)
        return "❌ **Error:** `anthropic` SDK is not installed."

    start = time.perf_counter()
    log_event(
        logger,
        logging.INFO,
        "ai.request.started",
        prompt_key=prompt_key,
        model=resolved_model,
        max_tokens=resolved_max_tokens,
        prompt_chars=len(full_prompt),
    )
    try:
        message = sdk_client.messages.create(
            model=resolved_model,
            max_tokens=resolved_max_tokens,
            messages=[{"role": "user", "content": full_prompt}],
        )
        first_block = message.content[0]
        text = getattr(first_block, "text", str(first_block))
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        usage = getattr(message, "usage", None)
        log_event(
            logger,
            logging.INFO,
            "ai.request.completed",
            prompt_key=prompt_key,
            model=resolved_model,
            elapsed_ms=elapsed_ms,
            response_chars=len(text),
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
        )
        return text
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        err_name = type(exc).__name__
        log_event(
            logger,
            logging.ERROR,
            "ai.request.failed",
            prompt_key=prompt_key,
            model=resolved_model,
            elapsed_ms=elapsed_ms,
            error_type=err_name,
            error=str(exc),
        )
        if err_name == "AuthenticationError":
            return "❌ **Authentication Error:** Invalid API key. Please check your Anthropic API key."
        if err_name == "RateLimitError":
            return "❌ **Rate Limit:** Too many requests. Please wait a moment and try again."
        return f"❌ **Error:** {exc}"
