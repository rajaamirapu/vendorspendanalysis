"""Tests for structured logging, observability context, and environment overrides."""

import json
import logging

from vsp.ai_client import get_default_api_key, get_default_max_tokens, get_default_model
from vsp.logging_utils import JsonFormatter, get_logger, log_event, observe_operation


def test_json_formatter_and_observe_operation(caplog) -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="vsp.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="hello",
        args=(),
        exc_info=None,
    )
    record.structured_fields = {"event": "test.event", "count": 3}
    parsed = json.loads(formatter.format(record))
    assert parsed["event"] == "test.event"
    assert parsed["count"] == 3

    log = get_logger("vsp.observe.test")
    with caplog.at_level(logging.INFO):
        with observe_operation(log, "unit.step", item_id=42):
            pass
    joined = " ".join(rec.message for rec in caplog.records)
    assert "unit.step.started" in joined
    assert "unit.step.completed" in joined


def test_env_helpers(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "  sk-ant-env-test  ")
    monkeypatch.setenv("VSP_MODEL", "claude-sonnet-4-5")
    monkeypatch.setenv("VSP_MAX_TOKENS", "1024")

    assert get_default_api_key() == "sk-ant-env-test"
    assert get_default_model() == "claude-sonnet-4-5"
    assert get_default_max_tokens() == 1024
