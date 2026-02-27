"""
Data loading and OLAP helper functions for the BI Assistant.
Uses the Global Retail Sales dataset (star-schema style dimensions and measures).
"""
from pathlib import Path
import pandas as pd

# Paths
DATA_DIR = Path(__file__).resolve().parent / "data"
CSV_PATH = DATA_DIR / "global_retail_sales.csv"

DIMENSIONS = [
    "order_date", "year", "quarter", "month", "month_name",
    "region", "country", "category", "subcategory", "customer_segment",
]
MEASURES = ["quantity", "unit_price", "revenue", "cost", "profit", "profit_margin"]


def load_data() -> pd.DataFrame:
    """Load the global retail sales CSV. Caller should cache this in Streamlit."""
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {CSV_PATH}. Run: python data/generate_dataset.py"
        )
    df = pd.read_csv(CSV_PATH)
    df["order_date"] = pd.to_datetime(df["order_date"])
    return df


def get_overview(df: pd.DataFrame) -> dict:
    """Return a dataset overview for the UI and for the LLM context."""
    return {
        "rows": len(df),
        "columns": list(df.columns),
        "dimensions": [c for c in DIMENSIONS if c in df.columns],
        "measures": [c for c in MEASURES if c in df.columns],
        "date_range": (
            f"{df['order_date'].min().strftime('%Y-%m-%d')} to "
            f"{df['order_date'].max().strftime('%Y-%m-%d')}"
        ),
        "regions": sorted(df["region"].dropna().unique().tolist()),
        "categories": sorted(df["category"].dropna().unique().tolist()),
        "segments": sorted(df["customer_segment"].dropna().unique().tolist()),
    }


def run_query(df: pd.DataFrame, query: str) -> tuple[pd.DataFrame | None, str]:
    """
    Execute a pandas-based "query" (simplified). Used as fallback when LLM
    returns structured instructions. For Tier 2, the LLM is the primary
    analyst; this supports optional tool use or fallback.
    Returns (result_df, message).
    """
    # Placeholder: real implementation could parse simple DSL or LLM-generated code
    return None, "Use the LLM to analyze the data; this helper is for extensions."
