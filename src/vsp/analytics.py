"""Deterministic spend aggregations, anomaly rules, savings, and compliance checks."""

from typing import Any

import pandas as pd

from vsp.config import HIGH_RISK_APPROVERS, THRESHOLD_LEVELS


def fmt_currency(value: float) -> str:
    """Format USD amounts concisely for cards and tables."""
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.0f}K"
    return f"${value:,.0f}"


def compute_spend_metrics(df: pd.DataFrame) -> dict[str, Any]:
    """Compute top-level KPI metrics and grouped spend tables."""
    total_spend = float(df["amount"].sum()) if len(df) > 0 else 0.0
    total_vendors = int(df["vendor"].nunique()) if len(df) > 0 else 0
    total_txns = int(len(df))
    avg_txn = float(df["amount"].mean()) if total_txns > 0 else 0.0

    if "category" in df.columns and total_txns > 0:
        spend_by_cat = (
            df.groupby("category", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
        )
        spend_by_cat["pct"] = (
            (spend_by_cat["amount"] / total_spend * 100).round(1) if total_spend else 0.0
        )
        top_category = str(spend_by_cat.iloc[0]["category"]) if len(spend_by_cat) > 0 else "N/A"
    else:
        spend_by_cat = pd.DataFrame(columns=["category", "amount", "pct"])
        top_category = "N/A"

    if total_txns > 0:
        spend_by_vendor = (
            df.groupby("vendor", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
        )
        spend_by_vendor["pct"] = (
            (spend_by_vendor["amount"] / total_spend * 100).round(1) if total_spend else 0.0
        )
    else:
        spend_by_vendor = pd.DataFrame(columns=["vendor", "amount", "pct"])

    if "business_unit" in df.columns and total_txns > 0:
        spend_by_bu = (
            df.groupby("business_unit", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=False)
        )
    else:
        spend_by_bu = pd.DataFrame(columns=["business_unit", "amount"])

    if "date" in df.columns and df["date"].notna().any():
        dated = df.dropna(subset=["date"]).copy()
        dated["month"] = dated["date"].dt.to_period("M").astype(str)
        monthly = (
            dated.groupby("month", as_index=False)["amount"]
            .sum()
            .sort_values("month")
        )
    else:
        monthly = pd.DataFrame(columns=["month", "amount"])

    return {
        "total_spend": total_spend,
        "total_vendors": total_vendors,
        "total_txns": total_txns,
        "avg_txn": avg_txn,
        "top_category": top_category,
        "spend_by_cat": spend_by_cat,
        "spend_by_vendor": spend_by_vendor,
        "spend_by_bu": spend_by_bu,
        "monthly": monthly,
    }


def detect_rule_anomalies(
    df: pd.DataFrame,
    thresholds: tuple[int, ...] = THRESHOLD_LEVELS,
) -> pd.DataFrame:
    """Flag transactions matching deterministic threshold, round-number, or weekend rules."""
    records: list[dict[str, Any]] = []
    near_threshold_targets = [t - 1 for t in thresholds]

    for idx, row in df.iterrows():
        amount = float(row["amount"])
        reasons: list[str] = []

        if any(abs(amount - target) < 2.0 for target in near_threshold_targets):
            reasons.append("Below-threshold amount")

        if amount >= 5000.0 and amount == round(amount, -3):
            reasons.append("Round-number transaction")

        if "date" in df.columns and pd.notna(row.get("date")):
            ts = pd.to_datetime(row["date"])
            if ts.weekday() >= 5:
                reasons.append("Weekend transaction")

        if reasons:
            records.append(
                {
                    "_source_index": idx,
                    "date": row.get("date", pd.NaT),
                    "vendor": row.get("vendor", ""),
                    "amount": amount,
                    "flags": ", ".join(reasons),
                }
            )

    columns = ["_source_index", "date", "vendor", "amount", "flags"]
    return pd.DataFrame(records, columns=columns)


def compute_consolidation_opportunities(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Compute per-category vendor counts and estimated 10% consolidation savings."""
    if "category" not in df.columns or len(df) == 0:
        empty = pd.DataFrame(
            columns=["category", "vendor_count", "amount", "est_savings_10pct", "consolidation_opp"]
        )
        return empty, 0.0

    grouped = (
        df.groupby("category", as_index=False)
        .agg(
            vendor_count=("vendor", "nunique"),
            amount=("amount", "sum"),
        )
        .sort_values("vendor_count", ascending=False)
    )
    grouped["est_savings_10pct"] = (grouped["amount"] * 0.10).round(0)
    grouped["consolidation_opp"] = grouped["vendor_count"].apply(
        lambda x: "High 🔴" if x >= 5 else ("Medium 🟡" if x >= 3 else "Low 🟢")
    )
    est_total = float(grouped.loc[grouped["vendor_count"] >= 3, "est_savings_10pct"].sum())
    return grouped, est_total


def split_tail_spend(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split vendors into strategic (~80% cumulative spend) and tail (>80% cumulative spend)."""
    total_spend = float(df["amount"].sum()) if len(df) > 0 else 0.0
    if total_spend <= 0.0:
        empty = pd.DataFrame(columns=["vendor", "amount", "cum_pct"])
        return empty, empty

    totals = (
        df.groupby("vendor", as_index=False)["amount"]
        .sum()
        .sort_values("amount", ascending=False)
    )
    totals["cum_pct"] = totals["amount"].cumsum() / total_spend * 100.0
    head = totals[totals["cum_pct"] <= 80.0].copy()
    tail = totals[totals["cum_pct"] > 80.0].copy()
    return head, tail


def scan_policy_violations(
    df: pd.DataFrame,
    thresholds: tuple[int, ...] = THRESHOLD_LEVELS,
) -> pd.DataFrame:
    """Evaluate transactions against deterministic spend policy rules."""
    violations: list[dict[str, Any]] = []
    near_threshold_targets = [t - 1 for t in thresholds]

    for _, row in df.iterrows():
        amount = float(row["amount"])
        category = str(row.get("category", "")) if pd.notna(row.get("category")) else ""
        approved_by = str(row.get("approved_by", "")) if pd.notna(row.get("approved_by")) else ""
        payment_status = (
            str(row.get("payment_status", "")) if pd.notna(row.get("payment_status")) else ""
        )
        date_val = row.get("date", pd.NaT)
        vendor_val = row.get("vendor", "")

        triggered: list[tuple[str, str]] = []

        if amount > 10_000.0:
            triggered.append(("Single-source >$10K (3 quotes required)", "High"))

        if category == "Travel & Expenses" and amount > 500.0 and approved_by not in HIGH_RISK_APPROVERS:
            triggered.append(("T&E >$500 requires VP approval", "High"))

        if amount >= 5_000.0 and amount == round(amount, -3):
            triggered.append(("Round number >$5K (estimate risk)", "Medium"))

        if any(abs(amount - target) < 5.0 for target in near_threshold_targets):
            triggered.append(("Below threshold flag ($9,999)", "Medium"))

        if payment_status == "Pending" and amount > 10_000.0:
            triggered.append(("Pending payment >$10K", "Medium"))

        for rule_name, severity in triggered:
            violations.append(
                {
                    "date": date_val,
                    "vendor": vendor_val,
                    "amount": amount,
                    "rule": rule_name,
                    "severity": severity,
                    "approved_by": approved_by,
                }
            )

    columns = ["date", "vendor", "amount", "rule", "severity", "approved_by"]
    return pd.DataFrame(violations, columns=columns)
