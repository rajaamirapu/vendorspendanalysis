"""Unit tests for deterministic spend analytics and compliance checks."""

import pandas as pd
import pytest

from vsp.analytics import (
    compute_consolidation_opportunities,
    compute_spend_metrics,
    detect_rule_anomalies,
    fmt_currency,
    scan_policy_violations,
    split_tail_spend,
)


@pytest.fixture
def sample_txns() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "invoice_id": "INV-1",
                "date": pd.Timestamp("2024-03-02"),  # Saturday
                "vendor": "Acme Cloud",
                "category": "IT & Software",
                "business_unit": "Engineering",
                "amount": 10000.0,
                "description": "Round cloud invoice",
                "approved_by": "Manager",
                "payment_status": "Pending",
            },
            {
                "invoice_id": "INV-2",
                "date": pd.Timestamp("2024-03-04"),  # Monday
                "vendor": "Acme Cloud",
                "category": "IT & Software",
                "business_unit": "Engineering",
                "amount": 9999.0,
                "description": "Just below 10k threshold",
                "approved_by": "Manager",
                "payment_status": "Paid",
            },
            {
                "invoice_id": "INV-3",
                "date": pd.Timestamp("2024-04-10"),
                "vendor": "Wayfarer Travel",
                "category": "Travel & Expenses",
                "business_unit": "Sales",
                "amount": 1200.0,
                "description": "Flight booking",
                "approved_by": "Manager",
                "payment_status": "Paid",
            },
            {
                "invoice_id": "INV-4",
                "date": pd.Timestamp("2024-05-15"),
                "vendor": "Micro Supply",
                "category": "Office Supplies",
                "business_unit": "Operations",
                "amount": 250.0,
                "description": "Staples",
                "approved_by": "Auto-approved",
                "payment_status": "Paid",
            },
        ]
    )


def test_fmt_currency() -> None:
    assert fmt_currency(2_500_000) == "$2.5M"
    assert fmt_currency(45_000) == "$45K"
    assert fmt_currency(850) == "$850"


def test_compute_spend_metrics(sample_txns: pd.DataFrame) -> None:
    metrics = compute_spend_metrics(sample_txns)
    assert metrics["total_spend"] == pytest.approx(21449.0)
    assert metrics["total_vendors"] == 3
    assert metrics["total_txns"] == 4
    assert metrics["top_category"] == "IT & Software"
    assert not metrics["monthly"].empty


def test_detect_rule_anomalies(sample_txns: pd.DataFrame) -> None:
    anomalies = detect_rule_anomalies(sample_txns)
    assert len(anomalies) == 2
    flags_joined = " | ".join(anomalies["flags"])
    assert "Round-number transaction" in flags_joined
    assert "Weekend transaction" in flags_joined
    assert "Below-threshold amount" in flags_joined


def test_consolidation_and_tail_spend(sample_txns: pd.DataFrame) -> None:
    cons_df, est_savings = compute_consolidation_opportunities(sample_txns)
    assert not cons_df.empty
    assert est_savings == 0.0  # No category has >= 3 unique vendors in fixture

    head, tail = split_tail_spend(sample_txns)
    assert len(head) >= 1
    assert len(tail) >= 1


def test_scan_policy_violations(sample_txns: pd.DataFrame) -> None:
    violations = scan_policy_violations(sample_txns)
    rules = set(violations["rule"])
    assert "Round number >$5K (estimate risk)" in rules
    assert "Pending payment >$10K" in rules
    assert "Below threshold flag ($9,999)" in rules
    assert "T&E >$500 requires VP approval" in rules
