# Vendor Spend Analysis (VSP)

Streamlit dashboard and Claude AI prompt runner for analyzing vendor spend CSV/XLSX datasets.

## Project Structure

```text
├── .devcontainer/devcontainer.json
├── .dockerignore
├── .env.example
├── .github/workflows/ci.yml
├── Dockerfile
├── launch.bat
├── launch.sh
├── pyproject.toml
├── requirements.lock
├── requirements.txt
├── vendor_spend_data.csv
├── src/vsp/
│   ├── __init__.py
│   ├── ai_client.py      # Anthropic Messages API wrapper, env overrides, and request telemetry
│   ├── analytics.py      # Deterministic metrics, anomalies, consolidation, tail spend, policy rules
│   ├── app.py            # Sidebar controls, dataset ingestion, and page routing
│   ├── config.py         # Thresholds, taxonomy map, and 13 prompt definitions
│   ├── data.py           # CSV/XLSX loading, schema normalization, and prompt row capping
│   ├── logging_utils.py  # Structured/JSON logging and operation duration observers
│   ├── styles.py         # Dashboard CSS styles
│   └── views.py          # Page renderers and Plotly visualizations
└── tests/
    ├── test_analytics.py
    ├── test_data_and_ai.py
    └── test_logging_and_env.py
```

## Setup & Usage

```bash
cp .env.example .env
pip install -c requirements.lock -e ".[dev]"
streamlit run src/vsp/app.py
```

## Docker & Dev Container

```bash
docker build -t vsp-app .
docker run --rm -p 8501:8501 --env-file .env vsp-app
```

## Testing & Linting

```bash
ruff check src tests
pytest -v
```
