"""Application constants, thresholds, and prompt definitions."""

from dataclasses import dataclass

DEFAULT_MODEL = "claude-sonnet-4-5"
DEFAULT_MAX_TOKENS = 2048
MAX_PROMPT_ROWS = 300
THRESHOLD_LEVELS = (5000, 10000, 25000, 50000)
HIGH_RISK_APPROVERS = ("VP", "Director")

UNSPSC_TAXONOMY_MAP = {
    "IT & Software": "43000000 — Information Technology",
    "Professional Services": "80000000 — Management & Business",
    "Marketing & Advertising": "82000000 — Editorial & Design",
    "Travel & Expenses": "90000000 — Travel & Food Services",
    "Facilities & Real Estate": "72000000 — Building & Construction",
    "HR & Recruitment": "93000000 — Politics & Civic Affairs",
    "Logistics & Freight": "78000000 — Transportation & Storage",
    "Raw Materials": "11000000 — Mineral & Textile",
    "Office Supplies": "44000000 — Office Equipment",
    "Utilities": "83000000 — Public Utilities",
}

CAT_ICONS = {
    "Spend Overview": "📊",
    "Vendor Analysis": "🏢",
    "Anomaly Detection": "🚨",
    "Savings Opportunities": "💰",
    "Category Mapping": "🏷️",
    "Policy Compliance": "⚖️",
}


@dataclass(frozen=True)
class PromptSpec:
    key: str
    label: str
    category: str
    icon: str
    template: str


PROMPTS: dict[str, PromptSpec] = {
    "executive_summary": PromptSpec(
        key="executive_summary",
        label="1 · Executive Spend Summary",
        category="Spend Overview",
        icon="📊",
        template=(
            "You are a procurement analyst. Analyze the following vendor spend data and produce "
            "an executive summary including:\n"
            "1. Total spend and period covered\n"
            "2. Top 5 spend categories (with % of total)\n"
            "3. Top 10 vendors by spend\n"
            "4. Month-over-month or quarter-on-quarter trend\n"
            "5. Notable observations or red flags\n\n"
            "Format with clear sections and a brief narrative. Be concise and data-driven.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "spend_by_bu": PromptSpec(
        key="spend_by_bu",
        label="2 · Spend by Business Unit",
        category="Spend Overview",
        icon="🏢",
        template=(
            "You are a finance analyst. Given the spend data below, break down total expenditure "
            "by business unit or cost center:\n"
            "- Total spend per unit\n"
            "- % of overall spend\n"
            "- Top 3 vendors per unit\n"
            "- Any units exceeding budget (if budget info is provided)\n\n"
            "Present as a structured table followed by 3–5 key insights.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "concentration_risk": PromptSpec(
        key="concentration_risk",
        label="3 · Vendor Concentration Risk",
        category="Vendor Analysis",
        icon="⚠️",
        template=(
            "Analyze the following vendor spend data for concentration risk:\n"
            "- Calculate what % of total spend goes to the top 1, 3, and 5 vendors\n"
            "- Flag any single vendor representing more than 20% of total spend\n"
            "- Identify categories with only one active vendor (single-source risk)\n"
            "- Recommend diversification actions where risk is high\n\n"
            "Be specific with vendor names and amounts.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "vendor_scorecard": PromptSpec(
        key="vendor_scorecard",
        label="4 · Vendor Performance Scorecard",
        category="Vendor Analysis",
        icon="🏆",
        template=(
            "Create a vendor performance scorecard from the spend data below. For each vendor include:\n"
            "- Total spend (period)\n"
            "- Transaction count\n"
            "- Average transaction value\n"
            "- Spend trend (growing / stable / declining)\n"
            "- Category they serve\n\n"
            "Rank vendors by total spend. Highlight any vendor with unusual transaction patterns "
            "(very high or low avg ticket).\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "duplicate_vendors": PromptSpec(
        key="duplicate_vendors",
        label="5 · Duplicate Vendor Detection",
        category="Vendor Analysis",
        icon="🔍",
        template=(
            "Review the vendor list in the spend data below and identify potential duplicate vendors — "
            'the same supplier appearing under slightly different names (e.g. "Microsoft Corp" vs '
            '"Microsoft Corporation" vs "MSFT").\n\n'
            "For each suspected duplicate:\n"
            "- List all name variants found\n"
            "- Show combined total spend if merged\n"
            "- Recommend canonical vendor name\n\n"
            "Also flag vendors with suspiciously similar names that may indicate data entry errors.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "unusual_transactions": PromptSpec(
        key="unusual_transactions",
        label="6 · Unusual Transaction Detector",
        category="Anomaly Detection",
        icon="🚨",
        template=(
            "You are a spend controls analyst. Scan the following transactions for anomalies:\n"
            "- Transactions significantly above or below the vendor's average\n"
            "- Purchases on weekends or holidays\n"
            "- Round-number transactions (potential estimates, not actuals)\n"
            "- Multiple transactions to same vendor on same day (possible split invoicing)\n"
            "- Transactions just below approval thresholds (e.g. $9,999 when threshold is $10,000)\n\n"
            "For each anomaly found, list: date, vendor, amount, anomaly type, and recommended action.\n\n"
            "TRANSACTION DATA:\n{data}"
        ),
    ),
    "spend_spikes": PromptSpec(
        key="spend_spikes",
        label="7 · Spend Spike Analysis",
        category="Anomaly Detection",
        icon="📈",
        template=(
            "Compare the spend data across two periods and identify significant spikes:\n"
            "- Any category or vendor with spend increase >30% vs prior period\n"
            "- New vendors appearing in the current period not in prior\n"
            "- Vendors with dramatic spend drops (possible contract end or offboarding)\n\n"
            "For each spike or anomaly explain likely cause if discernible from context, and flag "
            "those requiring follow-up.\n\n"
            "SPEND DATA (H1 vs H2 split automatically):\n{data}"
        ),
    ),
    "consolidation": PromptSpec(
        key="consolidation",
        label="8 · Consolidation Opportunities",
        category="Savings Opportunities",
        icon="💡",
        template=(
            "Analyze the spend data for vendor consolidation opportunities:\n"
            "- Identify categories with 5+ active vendors where spend is fragmented\n"
            "- Estimate potential savings from consolidating to 1–2 preferred vendors "
            "(assume 10–15% volume discount)\n"
            "- Prioritize opportunities by potential savings size\n"
            "- Flag categories where consolidation may not be advisable "
            "(e.g. professional services, specialized tech)\n\n"
            "Output as a ranked opportunity list with estimated savings range.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "tail_spend": PromptSpec(
        key="tail_spend",
        label="9 · Tail Spend Analysis",
        category="Savings Opportunities",
        icon="📉",
        template=(
            "Identify tail spend in the vendor data below. Tail spend = vendors with individually low "
            "total spend but collectively significant cost and high management overhead.\n\n"
            "Define tail as: vendors making up the bottom 80% of suppliers by count but representing "
            "<20% of total spend.\n\n"
            "For the tail vendors:\n"
            "- Total count and combined spend\n"
            "- Average spend per vendor\n"
            "- Top categories represented\n"
            "- Recommended approach: consolidate to marketplace, p-card, or preferred supplier\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "contract_compliance": PromptSpec(
        key="contract_compliance",
        label="10 · Contract Compliance Gaps",
        category="Savings Opportunities",
        icon="📋",
        template=(
            "Review the spend data for contract compliance gaps. Since we don't have contracted rates "
            "here, analyze based on:\n"
            "- Identify transactions that may indicate off-contract buying "
            "(unusual amounts, non-standard vendors)\n"
            "- Flag spend with vendors not likely on an approved vendor list based on spend patterns\n"
            "- Identify transactions just below approval thresholds (possible threshold circumvention)\n"
            "- Estimate potential risk exposure from compliance gaps\n\n"
            "Present findings sorted by risk level (High/Medium/Low), largest exposure first.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "auto_classify": PromptSpec(
        key="auto_classify",
        label="11 · Auto-Classify Spend Categories",
        category="Category Mapping",
        icon="🏷️",
        template=(
            "Classify each vendor/transaction in the spend data below into a standard spend category. "
            "Use these categories:\n"
            "IT & Software | Professional Services | Marketing & Advertising | Travel & Expenses | "
            "Facilities & Real Estate | HR & Recruitment | Logistics & Freight | Raw Materials | "
            "Office Supplies | Utilities | Other\n\n"
            "Review the existing category assignments and:\n"
            "1. Validate if current categories are correct\n"
            "2. Flag any misclassified transactions\n"
            "3. For each correction output: Vendor | Current Category | Suggested Category | "
            "Confidence (High/Medium/Low) | Notes\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "remap_taxonomy": PromptSpec(
        key="remap_taxonomy",
        label="12 · Remap to Standard Taxonomy",
        category="Category Mapping",
        icon="🗂️",
        template=(
            "Remap the existing spend categories in the data below to a UNSPSC-aligned taxonomy. "
            "For each existing category:\n"
            "- Identify the best matching UNSPSC level-2 segment\n"
            "- Suggest standardized category names\n"
            "- Flag any categories needing to be split\n"
            "- Provide confidence level for each mapping\n\n"
            "Then summarize: total spend by remapped category, and % of spend that maps cleanly vs. "
            "requires review.\n\n"
            "SPEND DATA:\n{data}"
        ),
    ),
    "policy_violations": PromptSpec(
        key="policy_violations",
        label="13 · Policy Violation Scan",
        category="Policy Compliance",
        icon="🚫",
        template=(
            "Review the following transactions against standard spend policy and flag violations:\n\n"
            "Policy rules applied:\n"
            "- Single-source purchases above $10,000 require 3 quotes\n"
            "- Hospitality/T&E spend above $500 per person requires VP approval\n"
            "- Software purchases must go through IT procurement (flag if approved_by is not IT/VP)\n"
            "- Any transaction marked \"Pending\" payment status requires review\n"
            "- Round-number transactions above $5,000 are flagged (potential estimates)\n"
            "- Transactions just below thresholds ($9,999 when limit is $10,000) are flagged\n\n"
            "For each violation: Date | Vendor | Amount | Policy rule breached | "
            "Severity (High/Medium/Low) | Recommended action\n\n"
            "TRANSACTION DATA:\n{data}"
        ),
    ),
}

CATEGORIES: dict[str, list[str]] = {}
for _key, _spec in PROMPTS.items():
    CATEGORIES.setdefault(_spec.category, []).append(_key)
