"""Tests for data ingestion, CSV prompt serialization, and Claude client wrapper."""

from types import SimpleNamespace

import pandas as pd
import pytest

from vsp.ai_client import build_prompt, run_spend_analysis
from vsp.data import SpendDataError, df_to_summary_csv, load_csv_bytes, normalize_spend_df


def test_normalize_spend_df_valid_and_invalid() -> None:
    df = pd.DataFrame({"vendor": ["A", "B"], "amount": ["100.5", "bad"]})
    cleaned = normalize_spend_df(df)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["amount"] == pytest.approx(100.5)

    with pytest.raises(SpendDataError):
        normalize_spend_df(pd.DataFrame({"amount": [10]}))


def test_load_csv_bytes_and_summary_cap() -> None:
    csv_bytes = b"vendor,amount\nV1,100\nV2,200\nV3,300\n"
    df = load_csv_bytes(csv_bytes)
    assert len(df) == 3

    capped = df_to_summary_csv(df, max_rows=2)
    lines = [line for line in capped.strip().splitlines() if line]
    assert len(lines) == 3  # header + 2 rows

    with pytest.raises(ValueError):
        df_to_summary_csv(df, max_rows=-1)


def test_run_spend_analysis_missing_key_and_mock_client() -> None:
    df = pd.DataFrame({"vendor": ["V1"], "amount": [500.0]})
    prompt_text = build_prompt("executive_summary", df)
    assert "V1" in prompt_text

    warn = run_spend_analysis("executive_summary", df, api_key="")
    assert "API key" in warn

    class FakeMessages:
        def create(self, **kwargs):
            return SimpleNamespace(content=[SimpleNamespace(text="Mock summary")])

    fake_client = SimpleNamespace(messages=FakeMessages())
    out = run_spend_analysis("executive_summary", df, api_key="sk-test", client=fake_client)
    assert out == "Mock summary"
