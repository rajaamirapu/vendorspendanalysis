# Vendor Spend Analysis (VSP)

Streamlit dashboard and Claude AI prompt runner for analyzing vendor spend CSV/XLSX datasets.

## Project Structure

```text
├── .github/workflows/ci.yml
├── pyproject.toml
├── requirements.txt
├── vendor_spend_data.csv
├── src/vsp/
│   ├── __init__.py
│   ├── ai_client.py      # Anthropic Messages API wrapper and prompt builder
│   ├── analytics.py      # Deterministic metrics, anomalies, consolidation, tail spend, policy rules
│   ├── app.py            # Streamlit UI pages and Plotly visualizations
│   ├── config.py         # Thresholds, taxonomy map, and 13 prompt definitions
│   └── data.py           # CSV/XLSX loading, schema normalization, and prompt row capping
└── tests/
    ├── test_analytics.py
    └── test_data_and_ai.py
```

## Setup & Usage

```bash
pip install -e ".[dev]"
streamlit run src/vsp/app.py
```

## Testing & Linting

```bash
pytest
ruff check src tests
```
