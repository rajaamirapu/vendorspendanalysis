"""Streamlit UI entry point for the Vendor Spend Analysis application."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from vsp.ai_client import run_spend_analysis
from vsp.analytics import (
    compute_consolidation_opportunities,
    compute_spend_metrics,
    detect_rule_anomalies,
    fmt_currency,
    scan_policy_violations,
    split_tail_spend,
)
from vsp.config import CATEGORIES, PROMPTS, UNSPSC_TAXONOMY_MAP
from vsp.data import SpendDataError, load_csv_bytes, load_excel_bytes, load_sample_data

st.set_page_config(
    page_title="Vendor Spend Analysis",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .main { background-color: #0f1117; }
    .metric-card {
        background: linear-gradient(135deg, #1e2130, #252a3d);
        border-radius: 12px;
        padding: 20px;
        border-left: 4px solid #4f8ef7;
        margin-bottom: 10px;
    }
    .metric-card h2 { color: #4f8ef7; font-size: 2rem; margin: 0; }
    .metric-card p  { color: #a0aec0; font-size: 0.85rem; margin: 4px 0 0; }
    .ai-result {
        background: linear-gradient(135deg, #1a1f35, #1e2642);
        border-radius: 12px;
        padding: 24px;
        border: 1px solid #3d4f7c;
        margin-top: 16px;
        color: #e2e8f0;
        line-height: 1.7;
    }
    .prompt-badge {
        display: inline-block;
        background: #2d3748;
        color: #90cdf4;
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 0.8rem;
        margin-bottom: 8px;
    }
    .sidebar-label {
        color: #718096;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 16px;
    }
    #MainMenu, footer { visibility: hidden; }
    .ai-scroll { max-height: 500px; overflow-y: auto; padding-right: 8px; }
</style>
""",
    unsafe_allow_html=True,
)


def _init_session_state() -> None:
    if "ai_results" not in st.session_state:
        st.session_state.ai_results = {}
    if "api_key" not in st.session_state:
        st.session_state.api_key = ""


def _render_ai_section(prompt_key: str, df: pd.DataFrame, api_key: str) -> None:
    spec = PROMPTS[prompt_key]
    cached = st.session_state.ai_results.get(prompt_key)
    prompt_idx = list(PROMPTS.keys()).index(prompt_key) + 1

    st.markdown(
        f'<div class="prompt-badge">{spec.icon} Prompt #{prompt_idx} — {spec.category}</div>',
        unsafe_allow_html=True,
    )
    col_btn, col_clear = st.columns([3, 1])
    with col_btn:
        run_clicked = st.button(
            f"🤖 Run AI Analysis: {spec.label}",
            key=f"run_{prompt_key}",
            width="stretch",
            type="primary" if not cached else "secondary",
        )
    with col_clear:
        if cached and st.button("🗑️ Clear", key=f"clear_{prompt_key}", width="stretch"):
            st.session_state.ai_results.pop(prompt_key, None)
            st.rerun()

    if run_clicked:
        if not api_key:
            st.error("Please enter your Anthropic API key in the sidebar first.")
        else:
            with st.spinner(f"Claude is analyzing your data using {spec.label}..."):
                st.session_state.ai_results[prompt_key] = run_spend_analysis(
                    prompt_key, df, api_key
                )
                st.rerun()

    if cached:
        st.markdown(
            f'<div class="ai-result"><div class="ai-scroll">{cached}</div></div>',
            unsafe_allow_html=True,
        )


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
            st.warning("⚠️ Enter key for AI analysis")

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
        2. Enter an **Anthropic API key** in the sidebar to run AI prompt analyses.
        3. Switch views in the sidebar to inspect spend, anomalies, savings, and policy checks.
        """
        )
        st.stop()

    metrics = compute_spend_metrics(df)
    total_spend = metrics["total_spend"]
    total_vendors = metrics["total_vendors"]
    total_txns = metrics["total_txns"]
    avg_txn = metrics["avg_txn"]
    top_category = metrics["top_category"]
    spend_by_cat = metrics["spend_by_cat"]
    spend_by_vendor = metrics["spend_by_vendor"]
    spend_by_bu = metrics["spend_by_bu"]
    monthly = metrics["monthly"]

    if "Dashboard" in page:
        st.markdown("# 💰 Vendor Spend Analysis Dashboard")
        period_str = (
            f"{df['date'].min().date()} → {df['date'].max().date()}"
            if "date" in df.columns and df["date"].notna().any()
            else "N/A"
        )
        st.markdown(
            f"*Data loaded: **{total_txns:,}** transactions | {total_vendors} vendors | Period: {period_str}*"
        )
        st.divider()

        cols = st.columns(5)
        kpis = [
            ("Total Spend", fmt_currency(total_spend), "All vendors combined"),
            ("Vendors", f"{total_vendors}", "Unique suppliers"),
            ("Transactions", f"{total_txns:,}", "Invoice count"),
            ("Avg Transaction", fmt_currency(avg_txn), "Per invoice"),
            ("Top Category", top_category.split(" ")[0], "By total spend"),
        ]
        for col, (title, value, sub) in zip(cols, kpis):
            with col:
                st.markdown(
                    f'<div class="metric-card"><p>{title}</p><h2>{value}</h2><p>{sub}</p></div>',
                    unsafe_allow_html=True,
                )

        st.divider()
        col_l, col_r = st.columns([1, 1])
        with col_l:
            if not spend_by_cat.empty:
                st.markdown("#### 📊 Spend by Category")
                fig_donut = px.pie(
                    spend_by_cat,
                    values="amount",
                    names="category",
                    hole=0.55,
                    color_discrete_sequence=px.colors.sequential.Plasma_r,
                )
                fig_donut.update_traces(textposition="inside", textinfo="percent+label")
                fig_donut.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0",
                    showlegend=False,
                    margin=dict(t=10, b=10, l=10, r=10),
                    height=360,
                )
                st.plotly_chart(fig_donut, width="stretch")

        with col_r:
            if not monthly.empty:
                st.markdown("#### 📈 Monthly Spend Trend")
                fig_trend = px.area(
                    monthly,
                    x="month",
                    y="amount",
                    color_discrete_sequence=["#4f8ef7"],
                    labels={"amount": "Spend ($)", "month": ""},
                )
                fig_trend.update_traces(fill="tozeroy", fillcolor="rgba(79,142,247,0.15)")
                fig_trend.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0",
                    xaxis=dict(showgrid=False, tickangle=-45),
                    yaxis=dict(showgrid=True, gridcolor="#2d3748"),
                    margin=dict(t=10, b=10),
                    height=360,
                )
                st.plotly_chart(fig_trend, width="stretch")

        col_l2, col_r2 = st.columns([1, 1])
        with col_l2:
            st.markdown("#### 🏆 Top 10 Vendors by Spend")
            top10 = spend_by_vendor.head(10).copy()
            fig_bar = px.bar(
                top10[::-1],
                x="amount",
                y="vendor",
                orientation="h",
                text="pct",
                color="pct",
                color_continuous_scale=["#68d391", "#f6ad55", "#fc8181"],
            )
            fig_bar.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig_bar.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                coloraxis_showscale=False,
                xaxis=dict(showgrid=True, gridcolor="#2d3748"),
                yaxis=dict(showgrid=False),
                margin=dict(t=10, b=10),
                height=380,
            )
            st.plotly_chart(fig_bar, width="stretch")

        with col_r2:
            if not spend_by_bu.empty:
                st.markdown("#### 🏢 Spend by Business Unit")
                fig_bu = px.bar(
                    spend_by_bu,
                    x="business_unit",
                    y="amount",
                    color="amount",
                    color_continuous_scale=px.colors.sequential.Blues_r,
                    labels={"amount": "Spend ($)", "business_unit": ""},
                )
                fig_bu.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0",
                    coloraxis_showscale=False,
                    xaxis=dict(showgrid=False, tickangle=-30),
                    yaxis=dict(showgrid=True, gridcolor="#2d3748"),
                    margin=dict(t=10, b=10),
                    height=380,
                )
                st.plotly_chart(fig_bu, width="stretch")

        st.markdown("#### ⚠️ Vendor Concentration Gauges")
        top1_pct = float(spend_by_vendor.head(1)["pct"].sum()) if len(spend_by_vendor) else 0.0
        top3_pct = float(spend_by_vendor.head(3)["pct"].sum()) if len(spend_by_vendor) else 0.0
        top5_pct = float(spend_by_vendor.head(5)["pct"].sum()) if len(spend_by_vendor) else 0.0

        for col, label, pct in [
            (st.columns(3)[0], "Top Vendor", top1_pct),
            (st.columns(3)[1], "Top 3 Vendors", top3_pct),
            (st.columns(3)[2], "Top 5 Vendors", top5_pct),
        ]:
            risk = "HIGH" if pct > 50 else ("MEDIUM" if pct > 30 else "LOW")
            risk_color = "#fc8181" if risk == "HIGH" else ("#f6ad55" if risk == "MEDIUM" else "#68d391")
            fig_g = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=round(pct, 1),
                    number={"suffix": "%", "font": {"color": "#e2e8f0", "size": 32}},
                    title={
                        "text": f"{label}<br><span style='color:{risk_color};font-size:14px'>Risk: {risk}</span>",
                        "font": {"color": "#a0aec0"},
                    },
                    gauge={
                        "axis": {"range": [0, 100], "tickcolor": "#718096"},
                        "bar": {"color": risk_color},
                        "bgcolor": "#1e2130",
                        "bordercolor": "#2d3748",
                        "steps": [
                            {"range": [0, 30], "color": "#1a3a2a"},
                            {"range": [30, 50], "color": "#3a2e14"},
                            {"range": [50, 100], "color": "#3a1a1a"},
                        ],
                    },
                )
            )
            fig_g.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                height=220,
                margin=dict(t=30, b=0, l=20, r=20),
            )
            col.plotly_chart(fig_g, width="stretch")

        st.divider()
        st.markdown("### 🤖 Quick AI Executive Summary")
        _render_ai_section("executive_summary", df, st.session_state.api_key)

        with st.expander("📋 Raw Data Preview (first 100 rows)", expanded=False):
            st.dataframe(df.head(100), width="stretch", height=300)

    elif "Spend Overview" in page:
        st.markdown("## 📊 Spend Overview")
        st.caption("Prompts 1–2: Executive summary and business unit breakdown")
        st.divider()

        if "date" in df.columns and "category" in df.columns and df["date"].notna().any():
            st.markdown("#### Category Spend Trend by Month")
            df_mc = df.dropna(subset=["date"]).copy()
            df_mc["month"] = df_mc["date"].dt.to_period("M").astype(str)
            pivot = df_mc.groupby(["month", "category"], as_index=False)["amount"].sum()
            fig_stack = px.bar(
                pivot,
                x="month",
                y="amount",
                color="category",
                barmode="stack",
                color_discrete_sequence=px.colors.qualitative.Bold,
                labels={"amount": "Spend ($)", "month": ""},
            )
            fig_stack.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                xaxis=dict(showgrid=False, tickangle=-45),
                yaxis=dict(showgrid=True, gridcolor="#2d3748"),
                legend=dict(orientation="h", y=-0.25),
                margin=dict(t=10, b=60),
                height=400,
            )
            st.plotly_chart(fig_stack, width="stretch")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Category Breakdown")
            display = spend_by_cat.copy()
            display["amount"] = display["amount"].apply(fmt_currency)
            display.columns = ["Category", "Spend", "% of Total"]
            st.dataframe(display, width="stretch", hide_index=True)

        with col2:
            if not spend_by_bu.empty:
                st.markdown("#### Business Unit Breakdown")
                bu_display = spend_by_bu.copy()
                bu_display["pct"] = (
                    (bu_display["amount"] / total_spend * 100).round(1) if total_spend else 0.0
                )
                bu_display["amount"] = bu_display["amount"].apply(fmt_currency)
                bu_display.columns = ["Business Unit", "Spend", "% of Total"]
                st.dataframe(bu_display, width="stretch", hide_index=True)

        st.divider()
        st.markdown("### 🤖 AI Analysis — Spend Overview")
        keys = CATEGORIES["Spend Overview"]
        for tab, key in zip(st.tabs([PROMPTS[k].label for k in keys]), keys):
            with tab:
                _render_ai_section(key, df, st.session_state.api_key)

    elif "Vendor Analysis" in page:
        st.markdown("## 🏢 Vendor Analysis")
        st.caption("Prompts 3–5: Concentration risk, performance scorecard, duplicate detection")
        st.divider()

        st.markdown("#### Vendor Spend Treemap")
        fig_tree = px.treemap(
            spend_by_vendor.head(20),
            path=["vendor"],
            values="amount",
            color="pct",
            color_continuous_scale=["#1a3a2a", "#f6ad55", "#fc8181"],
            color_continuous_midpoint=20,
        )
        fig_tree.update_traces(textinfo="label+value+percent root")
        fig_tree.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0",
            coloraxis_colorbar=dict(title="% Spend"),
            margin=dict(t=10, b=10),
            height=400,
        )
        st.plotly_chart(fig_tree, width="stretch")

        st.markdown("#### Vendor Statistics")
        vendor_stats = (
            df.groupby("vendor", as_index=False)
            .agg(
                total_spend=("amount", "sum"),
                tx_count=("amount", "count"),
                avg_tx=("amount", "mean"),
                min_tx=("amount", "min"),
                max_tx=("amount", "max"),
            )
            .sort_values("total_spend", ascending=False)
        )
        vendor_stats["% of Total"] = (
            (vendor_stats["total_spend"] / total_spend * 100).round(1) if total_spend else 0.0
        )
        vendor_stats["Cum %"] = vendor_stats["% of Total"].cumsum().round(1)

        display_stats = vendor_stats.copy()
        for col_name in ["total_spend", "avg_tx", "min_tx", "max_tx"]:
            display_stats[col_name] = display_stats[col_name].apply(fmt_currency)
        display_stats.columns = [
            "Vendor",
            "Total Spend",
            "# Txns",
            "Avg Txn",
            "Min Txn",
            "Max Txn",
            "% Share",
            "Cum %",
        ]
        st.dataframe(display_stats.head(25), width="stretch", hide_index=True, height=350)

        st.markdown("#### Pareto Chart — Vendor Concentration")
        pareto = vendor_stats.head(20).copy()
        pareto["cum_pct"] = (
            (pareto["total_spend"].cumsum() / total_spend * 100).round(1) if total_spend else 0.0
        )
        fig_pareto = make_subplots(specs=[[{"secondary_y": True}]])
        fig_pareto.add_trace(
            go.Bar(x=pareto["vendor"], y=pareto["total_spend"], name="Spend", marker_color="#4f8ef7"),
            secondary_y=False,
        )
        fig_pareto.add_trace(
            go.Scatter(
                x=pareto["vendor"],
                y=pareto["cum_pct"],
                name="Cum %",
                mode="lines+markers",
                marker_color="#f6ad55",
                line_width=2,
            ),
            secondary_y=True,
        )
        fig_pareto.add_hline(
            y=80, line_dash="dash", line_color="#fc8181", annotation_text="80% threshold", secondary_y=True
        )
        fig_pareto.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0",
            xaxis=dict(tickangle=-45, showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="#2d3748"),
            legend=dict(orientation="h", y=1.1),
            margin=dict(t=20, b=80),
            height=420,
        )
        st.plotly_chart(fig_pareto, width="stretch")

        st.divider()
        st.markdown("### 🤖 AI Analysis — Vendor Analysis")
        keys = CATEGORIES["Vendor Analysis"]
        for tab, key in zip(st.tabs([PROMPTS[k].label for k in keys]), keys):
            with tab:
                _render_ai_section(key, df, st.session_state.api_key)

    elif "Anomaly Detection" in page:
        st.markdown("## 🚨 Anomaly Detection")
        st.caption("Prompts 6–7: Unusual transactions and spend spikes")
        st.divider()

        anom_df = detect_rule_anomalies(df)
        if not anom_df.empty:
            st.markdown(f"#### ⚠️ Rule-Based Anomaly Flags ({len(anom_df)} detected)")
            flag_types = [
                ("🎯", "Below-threshold amount"),
                ("🔢", "Round-number transaction"),
                ("📅", "Weekend transaction"),
            ]
            cols = st.columns(3)
            for col, (icon, flag_label) in zip(cols, flag_types):
                count = int(anom_df["flags"].str.contains(flag_label, regex=False).sum())
                with col:
                    st.markdown(
                        f'<div class="metric-card"><p>{icon} {flag_label}</p>'
                        f'<h2 style="color:#f6ad55">{count}</h2><p>transactions flagged</p></div>',
                        unsafe_allow_html=True,
                    )

            df_plot = df.copy()
            df_plot["is_anomaly"] = df_plot.index.isin(anom_df["_source_index"])
            df_plot["color"] = df_plot["is_anomaly"].map({True: "Anomaly 🚨", False: "Normal ✅"})
            hover_cols = ["vendor", "category"] if "category" in df_plot.columns else ["vendor"]
            fig_scatter = px.scatter(
                df_plot,
                x="date" if "date" in df_plot.columns else df_plot.index,
                y="amount",
                color="color",
                hover_data=hover_cols,
                color_discrete_map={"Anomaly 🚨": "#fc8181", "Normal ✅": "#4f8ef7"},
                opacity=0.7,
            )
            fig_scatter.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                height=380,
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="#2d3748"),
                margin=dict(t=10, b=10),
            )
            st.plotly_chart(fig_scatter, width="stretch")

            with st.expander("📋 Anomaly Details Table", expanded=False):
                st.dataframe(
                    anom_df[["date", "vendor", "amount", "flags"]].sort_values(
                        "amount", ascending=False
                    ),
                    width="stretch",
                    hide_index=True,
                )
        else:
            st.info("No rule-based anomalies detected in the current dataset.")

        if "date" in df.columns and "category" in df.columns and df["date"].notna().any():
            st.markdown("#### 📈 Period-over-Period Spend Comparison (H1 vs H2)")
            df_h = df.dropna(subset=["date"]).copy()
            midpoint = df_h["date"].min() + (df_h["date"].max() - df_h["date"].min()) / 2
            df_h["period"] = df_h["date"].apply(
                lambda d: "H2 (Recent)" if d >= midpoint else "H1 (Prior)"
            )
            period_cat = df_h.groupby(["period", "category"], as_index=False)["amount"].sum()
            fig_compare = px.bar(
                period_cat,
                x="category",
                y="amount",
                color="period",
                barmode="group",
                color_discrete_map={"H1 (Prior)": "#4f8ef7", "H2 (Recent)": "#f6ad55"},
                labels={"amount": "Spend ($)", "category": ""},
            )
            fig_compare.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                height=380,
                xaxis=dict(tickangle=-30, showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="#2d3748"),
                legend=dict(orientation="h", y=1.1),
                margin=dict(t=20, b=70),
            )
            st.plotly_chart(fig_compare, width="stretch")

        st.divider()
        st.markdown("### 🤖 AI Analysis — Anomaly Detection")
        keys = CATEGORIES["Anomaly Detection"]
        for tab, key in zip(st.tabs([PROMPTS[k].label for k in keys]), keys):
            with tab:
                _render_ai_section(key, df, st.session_state.api_key)

    elif "Savings Opportunities" in page:
        st.markdown("## 💰 Savings Opportunities")
        st.caption("Prompts 8–10: Consolidation, tail spend, contract compliance")
        st.divider()

        if "category" in df.columns:
            cons_df, total_est_savings = compute_consolidation_opportunities(df)
            st.markdown("#### 🎯 Consolidation Opportunity Matrix")
            col_l, col_r = st.columns([1, 1])

            with col_l:
                fig_bubble = px.scatter(
                    cons_df,
                    x="vendor_count",
                    y="amount",
                    size="est_savings_10pct",
                    color="vendor_count",
                    hover_name="category",
                    hover_data={"est_savings_10pct": ":,.0f"},
                    color_continuous_scale=["#68d391", "#f6ad55", "#fc8181"],
                    labels={"vendor_count": "# Vendors", "amount": "Total Spend ($)"},
                )
                fig_bubble.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0",
                    coloraxis_showscale=False,
                    xaxis=dict(showgrid=True, gridcolor="#2d3748"),
                    yaxis=dict(showgrid=True, gridcolor="#2d3748"),
                    margin=dict(t=10, b=10),
                    height=380,
                )
                st.plotly_chart(fig_bubble, width="stretch")

            with col_r:
                st.markdown("#### Consolidation Opportunity Table")
                display_cons = cons_df.copy()
                display_cons["amount"] = display_cons["amount"].apply(fmt_currency)
                display_cons["est_savings_10pct"] = display_cons["est_savings_10pct"].apply(
                    lambda x: fmt_currency(float(x))
                )
                display_cons.columns = [
                    "Category",
                    "# Vendors",
                    "Total Spend",
                    "Est. Savings (10%)",
                    "Opportunity",
                ]
                st.dataframe(display_cons, width="stretch", hide_index=True)
                st.markdown(
                    f'<div class="metric-card"><p>💡 Estimated Savings (10% consolidation)</p>'
                    f"<h2>{fmt_currency(total_est_savings)}</h2>"
                    f"<p>from categories with 3+ vendors</p></div>",
                    unsafe_allow_html=True,
                )

        st.markdown("#### 📉 Tail Spend Analysis")
        head_vendors, tail_vendors = split_tail_spend(df)
        t_cols = st.columns(3)
        avg_tail = float(tail_vendors["amount"].mean()) if len(tail_vendors) > 0 else 0.0
        with t_cols[0]:
            st.markdown(
                f'<div class="metric-card"><p>🏠 Strategic Vendors (~80% spend)</p>'
                f"<h2>{len(head_vendors)}</h2>"
                f"<p>{fmt_currency(float(head_vendors['amount'].sum()))} spend</p></div>",
                unsafe_allow_html=True,
            )
        with t_cols[1]:
            st.markdown(
                f'<div class="metric-card"><p>📉 Tail Vendors</p>'
                f'<h2 style="color:#f6ad55">{len(tail_vendors)}</h2>'
                f"<p>{fmt_currency(float(tail_vendors['amount'].sum()))} combined spend</p></div>",
                unsafe_allow_html=True,
            )
        with t_cols[2]:
            st.markdown(
                f'<div class="metric-card"><p>📊 Avg Tail Vendor Spend</p>'
                f"<h2>{fmt_currency(avg_tail)}</h2><p>per vendor in period</p></div>",
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("### 🤖 AI Analysis — Savings Opportunities")
        keys = CATEGORIES["Savings Opportunities"]
        for tab, key in zip(st.tabs([PROMPTS[k].label for k in keys]), keys):
            with tab:
                _render_ai_section(key, df, st.session_state.api_key)

    elif "Category Mapping" in page:
        st.markdown("## 🏷️ Category Mapping & Taxonomy")
        st.caption("Prompts 11–12: Auto-classify transactions and remap to standard taxonomy")
        st.divider()

        if "category" in df.columns:
            col_l, col_r = st.columns([1, 1])
            with col_l:
                st.markdown("#### Current Category Distribution")
                fig_cat_bar = px.bar(
                    spend_by_cat,
                    x="pct",
                    y="category",
                    orientation="h",
                    color="pct",
                    color_continuous_scale=px.colors.sequential.Blues,
                    text="pct",
                    labels={"pct": "% of Spend", "category": ""},
                )
                fig_cat_bar.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig_cat_bar.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0",
                    coloraxis_showscale=False,
                    xaxis=dict(showgrid=True, gridcolor="#2d3748"),
                    yaxis=dict(showgrid=False),
                    margin=dict(t=10, b=10),
                    height=400,
                )
                st.plotly_chart(fig_cat_bar, width="stretch")

            with col_r:
                st.markdown("#### Vendor ↔ Category Matrix (Top 15)")
                top_vendors_list = spend_by_vendor.head(15)["vendor"].tolist()
                heat_df = (
                    df[df["vendor"].isin(top_vendors_list)]
                    .groupby(["vendor", "category"], as_index=False)["amount"]
                    .sum()
                )
                heat_pivot = heat_df.pivot(index="vendor", columns="category", values="amount").fillna(0)
                fig_heat = px.imshow(
                    heat_pivot,
                    color_continuous_scale="Blues",
                    aspect="auto",
                    labels=dict(color="Spend ($)"),
                )
                fig_heat.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0",
                    coloraxis_showscale=True,
                    xaxis=dict(tickangle=-45),
                    margin=dict(t=10, b=80, l=10),
                    height=400,
                )
                st.plotly_chart(fig_heat, width="stretch")

        st.markdown("#### 📚 UNSPSC Standard Category Mapping Reference")
        map_df = pd.DataFrame(
            list(UNSPSC_TAXONOMY_MAP.items()),
            columns=["Current Category", "UNSPSC Segment"],
        )
        st.dataframe(map_df, width="stretch", hide_index=True)

        st.divider()
        st.markdown("### 🤖 AI Analysis — Category Mapping")
        keys = CATEGORIES["Category Mapping"]
        for tab, key in zip(st.tabs([PROMPTS[k].label for k in keys]), keys):
            with tab:
                _render_ai_section(key, df, st.session_state.api_key)

    elif "Policy Compliance" in page:
        st.markdown("## ⚖️ Policy Compliance")
        st.caption("Prompt 13: Policy violation scan against spend controls")
        st.divider()

        viol_df = scan_policy_violations(df)
        if not viol_df.empty:
            total_viol_spend = float(viol_df["amount"].sum())
            high_sev = int((viol_df["severity"] == "High").sum())
            v_cols = st.columns(3)
            with v_cols[0]:
                st.markdown(
                    f'<div class="metric-card"><p>🚫 Total Violations</p>'
                    f'<h2 style="color:#fc8181">{len(viol_df)}</h2>'
                    f"<p>across {viol_df['rule'].nunique()} policy rules</p></div>",
                    unsafe_allow_html=True,
                )
            with v_cols[1]:
                st.markdown(
                    f'<div class="metric-card"><p>🔴 High Severity</p>'
                    f'<h2 style="color:#fc8181">{high_sev}</h2>'
                    f"<p>require immediate review</p></div>",
                    unsafe_allow_html=True,
                )
            with v_cols[2]:
                st.markdown(
                    f'<div class="metric-card"><p>💸 Spend at Risk</p>'
                    f'<h2 style="color:#f6ad55">{fmt_currency(total_viol_spend)}</h2>'
                    f"<p>non-compliant transactions</p></div>",
                    unsafe_allow_html=True,
                )

            st.markdown("#### Violations by Policy Rule")
            rule_counts = (
                viol_df.groupby("rule", as_index=False)
                .agg(count=("amount", "count"), total_spend=("amount", "sum"))
                .sort_values("total_spend", ascending=False)
            )
            fig_viol = px.bar(
                rule_counts,
                x="total_spend",
                y="rule",
                orientation="h",
                color="count",
                color_continuous_scale=["#f6ad55", "#fc8181"],
                text="count",
                labels={"total_spend": "Spend at Risk ($)", "rule": "", "count": "# Violations"},
            )
            fig_viol.update_traces(texttemplate="%{text} violations", textposition="outside")
            fig_viol.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                coloraxis_showscale=False,
                xaxis=dict(showgrid=True, gridcolor="#2d3748"),
                yaxis=dict(showgrid=False),
                margin=dict(t=10, b=10),
                height=360,
            )
            st.plotly_chart(fig_viol, width="stretch")

            with st.expander("📋 Violation Detail Table", expanded=True):
                display_v = viol_df.copy()
                display_v["amount"] = display_v["amount"].apply(fmt_currency)
                display_v["severity"] = display_v["severity"].apply(
                    lambda s: f"🔴 {s}" if s == "High" else f"🟡 {s}"
                )
                st.dataframe(
                    display_v.sort_values("severity", ascending=False),
                    width="stretch",
                    hide_index=True,
                    height=300,
                )
        else:
            st.success("✅ No rule-based policy violations detected.")

        st.divider()
        st.markdown("### 🤖 AI Analysis — Policy Compliance (Prompt 13)")
        _render_ai_section("policy_violations", df, st.session_state.api_key)

    st.divider()
    st.markdown(
        "<center><small>💰 Vendor Spend Analysis · Powered by Claude AI · Built with Streamlit</small></center>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
