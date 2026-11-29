"""Streamlit UI entry point for the Vendor Spend Analysis application."""

import logging
import pandas as pd
import streamlit as st

from vsp.ai_client import get_default_api_key
from vsp.analytics import compute_spend_metrics
from vsp.data import SpendDataError, load_csv_bytes, load_excel_bytes, load_sample_data
from vsp.logging_utils import get_logger, log_event
from vsp.styles import DASHBOARD_CSS
from vsp.views import (
    render_anomaly_page,
    render_category_mapping_page,
    render_dashboard_page,
    render_policy_page,
    render_savings_page,
    render_spend_overview_page,
    render_vendor_analysis_page,
)

logger = get_logger("vsp.app")

st.set_page_config(
    page_title="Vendor Spend Analysis",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)


def _init_session_state() -> None:
    if "ai_results" not in st.session_state:
        st.session_state.ai_results = {}
    if "api_key" not in st.session_state:
        st.session_state.api_key = get_default_api_key()


def _load_dataset(data_source: str, uploaded_file) -> pd.DataFrame | None:
    if data_source == "📊 Use Sample Data":
        df = load_sample_data()
        if df is None:
            st.error("Sample data file `vendor_spend_data.csv` was not found.")
        return df

    if uploaded_file is None:
        return None

    try:
        payload = uploaded_file.getvalue()
        if uploaded_file.name.lower().endswith(".xlsx"):
            return load_excel_bytes(payload)
        return load_csv_bytes(payload)
    except SpendDataError as exc:
        st.error(f"Invalid data format: {exc}")
        return None
    except Exception as exc:
        log_event(logger, logging.ERROR, "app.upload_failed", file=uploaded_file.name, error=str(exc))
        st.error(f"Error reading file: {exc}")
        return None


def main() -> None:
    _init_session_state()

    with st.sidebar:
        st.image("https://img.icons8.com/color/96/money-bag.png", width=60)
        st.markdown("## 💰 Vendor Spend AI")
        st.markdown("*Spend analytics + Claude AI insights*")
        st.divider()

        st.markdown('<p class="sidebar-label">🔑 Claude API Key</p>', unsafe_allow_html=True)
        api_input = st.text_input(
            "API Key",
            value=st.session_state.api_key,
            type="password",
            label_visibility="collapsed",
            placeholder="sk-ant-api03-...",
        )
        if api_input != st.session_state.api_key:
            st.session_state.api_key = api_input

        if st.session_state.api_key:
            st.success("✅ API key set")
        else:
            st.warning("⚠️ Enter key or set ANTHROPIC_API_KEY")

        st.divider()
        st.markdown('<p class="sidebar-label">📂 Data Source</p>', unsafe_allow_html=True)
        data_source = st.radio(
            "data",
            ["📊 Use Sample Data", "📁 Upload My CSV"],
            label_visibility="collapsed",
        )
        uploaded_file = None
        if data_source == "📁 Upload My CSV":
            uploaded_file = st.file_uploader(
                "Upload CSV or Excel",
                type=["csv", "xlsx"],
                label_visibility="collapsed",
            )

        st.divider()
        st.markdown('<p class="sidebar-label">📐 Navigation</p>', unsafe_allow_html=True)
        page = st.radio(
            "nav",
            [
                "🏠 Dashboard",
                "📊 Spend Overview",
                "🏢 Vendor Analysis",
                "🚨 Anomaly Detection",
                "💰 Savings Opportunities",
                "🏷️ Category Mapping",
                "⚖️ Policy Compliance",
            ],
            label_visibility="collapsed",
        )
        st.divider()
        st.caption("Streamlit + Anthropic Claude · 13 Prompts across 6 Categories")

    df = _load_dataset(data_source, uploaded_file)
    if df is None:
        st.markdown(
            """
        # 💰 Vendor Spend Analysis
        ### Vendor Spend Dashboard

        1. Select **Use Sample Data** or upload a **CSV / XLSX** file with `vendor` and `amount` columns.
        2. Enter an **Anthropic API key** (or set `ANTHROPIC_API_KEY` from `.env.example`) to run AI prompts.
        3. Switch views in the sidebar to inspect spend, anomalies, savings, and policy checks.
        """
        )
        st.stop()

    log_event(logger, logging.INFO, "app.page_viewed", page=page, rows=len(df))
    metrics = compute_spend_metrics(df)
    api_key = st.session_state.api_key

    if "Dashboard" in page:
        render_dashboard_page(df, metrics, api_key)
    elif "Spend Overview" in page:
        render_spend_overview_page(df, metrics, api_key)
    elif "Vendor Analysis" in page:
        render_vendor_analysis_page(df, metrics, api_key)
    elif "Anomaly Detection" in page:
        render_anomaly_page(df, api_key)
    elif "Savings Opportunities" in page:
        render_savings_page(df, api_key)
    elif "Category Mapping" in page:
        render_category_mapping_page(df, metrics, api_key)
    elif "Policy Compliance" in page:
        render_policy_page(df, api_key)

    st.divider()
    st.markdown(
        "<center><small>💰 Vendor Spend Analysis · Powered by Claude AI · Built with Streamlit</small></center>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
