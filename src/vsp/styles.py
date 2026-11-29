"""Custom stylesheet definitions for the Streamlit dashboard."""

DASHBOARD_CSS = """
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
"""
