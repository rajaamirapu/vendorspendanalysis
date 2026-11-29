"""Data loading, validation, and serialization utilities."""

from io import BytesIO
import logging
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from vsp.logging_utils import get_logger, log_event, observe_operation

REQUIRED_COLUMNS = ("vendor", "amount")
logger = get_logger("vsp.data")


class SpendDataError(ValueError):
    """Raised when uploaded or sample spend data cannot be parsed or validated."""


def normalize_spend_df(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize a vendor spend DataFrame."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        log_event(logger, logging.WARNING, "data.validation_failed", missing_columns=missing)
        raise SpendDataError(f"Missing required columns: {', '.join(missing)}")

    initial_rows = len(df)
    cleaned = df.copy()
    cleaned["amount"] = pd.to_numeric(cleaned["amount"], errors="coerce")
    cleaned = cleaned.dropna(subset=["amount", "vendor"]).copy()

    if "date" in cleaned.columns:
        cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")

    log_event(
        logger,
        logging.INFO,
        "data.normalized",
        initial_rows=initial_rows,
        valid_rows=len(cleaned),
        dropped_rows=initial_rows - len(cleaned),
    )
    return cleaned


def load_csv_bytes(source: str | Path | BinaryIO | bytes) -> pd.DataFrame:
    """Load a CSV file or byte stream into a normalized DataFrame."""
    with observe_operation(logger, "data.load_csv"):
        raw = pd.read_csv(BytesIO(source)) if isinstance(source, bytes) else pd.read_csv(source)
        return normalize_spend_df(raw)


def load_excel_bytes(source: str | Path | BinaryIO | bytes) -> pd.DataFrame:
    """Load an Excel workbook or byte stream into a normalized DataFrame."""
    with observe_operation(logger, "data.load_excel"):
        raw = pd.read_excel(BytesIO(source)) if isinstance(source, bytes) else pd.read_excel(source)
        return normalize_spend_df(raw)


def load_sample_data(sample_path: str | Path | None = None) -> pd.DataFrame | None:
    """Load sample vendor spend CSV if present."""
    path = (
        Path(sample_path)
        if sample_path is not None
        else Path(__file__).resolve().parents[2] / "vendor_spend_data.csv"
    )
    if not path.exists():
        log_event(logger, logging.WARNING, "data.sample_missing", path=str(path))
        return None
    return load_csv_bytes(path)


def df_to_summary_csv(df: pd.DataFrame, max_rows: int = 300) -> str:
    """Serialize up to max_rows of a DataFrame into CSV text for LLM prompts."""
    if max_rows < 0:
        raise ValueError("max_rows must be non-negative")
    sample = df.head(max_rows) if len(df) > max_rows else df
    log_event(
        logger,
        logging.DEBUG,
        "data.prompt_serialized",
        total_rows=len(df),
        serialized_rows=len(sample),
        max_rows=max_rows,
    )
    return sample.to_csv(index=False)
