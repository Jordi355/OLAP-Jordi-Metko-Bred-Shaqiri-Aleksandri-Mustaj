"""
OLAP BI Assistant — Tier 2 Streamlit application.
Data loading (cached), dataset overview, chat input, LLM integration, results display.
"""
import os
import re
import streamlit as st
import pandas as pd
from pathlib import Path

# Load .env from project root (optional; Streamlit secrets take precedence)
_env_path = Path(__file__).resolve().parent / ".env"
if _env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(_env_path)
    except ImportError:
        pass

from data_utils import load_data, get_overview, DIMENSIONS, MEASURES
from prompts import build_system_prompt, build_user_message

# Page config
st.set_page_config(page_title="OLAP BI Assistant", page_icon="📊", layout="wide")

# Cache data load
@st.cache_data
def get_data():
    return load_data()


def get_openai_api_key():
    """Resolve OpenAI API key: .env first, then Streamlit secrets."""
    env_key = os.getenv("OPENAI_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()
    try:
        if hasattr(st, "secrets") and st.secrets and st.secrets.get("OPENAI_API_KEY"):
            return st.secrets["OPENAI_API_KEY"]
    except Exception:
        pass
    return None


def call_llm(system: str, user_msg: str, api_key: str) -> str:
    """Call OpenAI API; return assistant text."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        model = None
        try:
            if hasattr(st, "secrets") and st.secrets:
                model = st.secrets.get("OPENAI_MODEL")
        except Exception:
            pass
        r = client.chat.completions.create(
            model=model or os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            max_tokens=2000,
        )
        return (r.choices[0].message.content or "").strip()
    except Exception as e:
        return f"**API Error:** {e}"


def extract_and_run_python(response: str, df: pd.DataFrame) -> tuple[str, pd.DataFrame | None, pd.DataFrame | pd.Series | None]:
    """Extract ```python ... ``` blocks, run in a sandbox with `df`, return (clean_response, table_df, chart_data).
    Supports: result as dict with table_data and/or chart_data; or result/df_out as DataFrame (table only)."""
    block = re.search(r"```python\s*(.*?)```", response, re.DOTALL | re.IGNORECASE)
    if not block:
        return response, None, None
    code = block.group(1).strip()
    clean = re.sub(r"```python\s*.*?```", "[Chart/table generated below]", response, flags=re.DOTALL | re.IGNORECASE).strip()
    try:
        local: dict = {"df": df, "pd": pd}
        exec(code, {"pd": pd}, local)
        result = local.get("result") or local.get("df_out")
        if isinstance(result, dict):
            table_df = result.get("table_data")
            chart_data = result.get("chart_data")
            if isinstance(table_df, pd.DataFrame):
                pass  # use as-is
            else:
                table_df = None
            if chart_data is not None and (isinstance(chart_data, pd.Series) or isinstance(chart_data, pd.DataFrame)):
                pass  # use as-is for chart
            else:
                chart_data = None
            return clean, table_df, chart_data
        if isinstance(result, pd.DataFrame):
            return clean, result, None
        return clean, None, None
    except Exception:
        return response, None, None  # keep original if execution fails


def _render_chart(chart_data: pd.DataFrame | pd.Series) -> None:
    """Render chart_data as a bar chart. Accepts Series (index = x, values = y) or DataFrame."""
    if isinstance(chart_data, pd.Series):
        # Streamlit bar_chart uses first column as x, rest as y; put index as first column
        chart_df = chart_data.reset_index()
        if chart_df.columns[-1] == 0:
            chart_df = chart_df.rename(columns={0: "value"})
    else:
        chart_df = chart_data
    if chart_df is not None and not chart_df.empty:
        st.bar_chart(chart_df, use_container_width=True)


def main():
    st.title("📊 OLAP BI Assistant")
    st.caption("Ask questions about Global Retail Sales. Supports Slice, Dice, Group & Summarize, Drill-Down, and Compare.")

    # Load data
    try:
        df = get_data()
    except FileNotFoundError as e:
        st.error(str(e))
        return

    overview = get_overview(df)
    api_key = get_openai_api_key()
    if not api_key:
        st.warning("Configure `OPENAI_API_KEY` in `.env` or `.streamlit/secrets.toml` to use the chat.")

    # Sidebar: dataset overview
    with st.sidebar:
        st.header("Dataset overview")
        st.write(f"**Rows:** {overview['rows']:,}")
        st.write(f"**Date range:** {overview['date_range']}")
        st.write("**Dimensions:**", ", ".join(overview["dimensions"]))
        st.write("**Measures:**", ", ".join(overview["measures"]))
        st.write("**Regions:**", ", ".join(overview["regions"]))
        st.write("**Categories:**", ", ".join(overview["categories"]))

    # Chat
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("chart_data") is not None:
                _render_chart(msg["chart_data"])
            if msg.get("table") is not None:
                st.dataframe(msg["table"], use_container_width=True)

    if prompt := st.chat_input("Ask about sales, regions, categories, trends..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            system = build_system_prompt(overview)
            sample = df.head(3).to_string() if len(df) else ""
            user_msg = build_user_message(prompt, sample)
            response = call_llm(system, user_msg, api_key) if api_key else "Configure an API key to get answers."
            response, result_df, chart_data = extract_and_run_python(response, df)
            st.markdown(response)
            if chart_data is not None:
                _render_chart(chart_data)
            if result_df is not None and not result_df.empty:
                st.dataframe(result_df, use_container_width=True)
        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "table": result_df if result_df is not None else None,
            "chart_data": chart_data if chart_data is not None else None,
        })

    # Example queries
    st.sidebar.header("Example queries")
    for q in [
        "Show only 2024 data",
        "Electronics in Europe",
        "Total revenue by region",
        "Break down Q4 by month",
        "Compare 2023 vs 2024",
    ]:
        st.sidebar.caption(f"• {q}")


if __name__ == "__main__":
    main()
