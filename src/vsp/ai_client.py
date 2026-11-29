"""Anthropic Claude client wrapper for running vendor spend prompts."""

import anthropic
import pandas as pd

from vsp.config import DEFAULT_MAX_TOKENS, DEFAULT_MODEL, PROMPTS
from vsp.data import df_to_summary_csv


def build_prompt(prompt_key: str, df: pd.DataFrame, max_rows: int = 300) -> str:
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
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    client: anthropic.Anthropic | None = None,
) -> str:
    """Execute a spend analysis prompt via Anthropic Messages API and return text."""
    if not api_key or not api_key.strip():
        return "⚠️ Please enter an Anthropic API key before running AI analysis."

    full_prompt = build_prompt(prompt_key, df)
    sdk_client = client if client is not None else anthropic.Anthropic(api_key=api_key.strip())

    try:
        message = sdk_client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": full_prompt}],
        )
        first_block = message.content[0]
        return getattr(first_block, "text", str(first_block))
    except anthropic.AuthenticationError:
        return "❌ **Authentication Error:** Invalid API key. Please check your Anthropic API key."
    except anthropic.RateLimitError:
        return "❌ **Rate Limit:** Too many requests. Please wait a moment and try again."
    except Exception as exc:
        return f"❌ **Error:** {exc}"
