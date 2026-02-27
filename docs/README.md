# OLAP BI Assistant — Tier 2

Streamlit web application for the Business Intelligence OLAP Assistant capstone (Tier 2: Builder).

## Features

- **Data loading (cached):** Global Retail Sales CSV loaded once and cached.
- **Dataset overview:** Sidebar shows dimensions, measures, date range, regions, categories.
- **Chat input:** Natural language questions about the data.
- **LLM integration:** OpenAI API for analysis and suggested follow-ups.
- **Results display:** Markdown answers plus optional tables from LLM-suggested pandas code.
- **Error handling:** Missing data or API keys show clear messages.

## OLAP operations supported

| Operation         | Example query             |
| ----------------- | ------------------------- |
| Slice             | "Show only 2024 data"     |
| Dice              | "Electronics in Europe"   |
| Group & Summarize | "Total revenue by region" |
| Drill-Down        | "Break down Q4 by month"  |
| Compare           | "Compare 2023 vs 2024"    |

## Setup

1. **Create virtual environment (recommended):**

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate   # Windows: .venv\Scripts\activate
    ```

2. **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

3. **Generate dataset (if not present):**

    ```bash
    python data/generate_dataset.py
    ```

    This creates `data/global_retail_sales.csv` (10,000 rows).

4. **Configure API key:**
    - Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
    - Add your `OPENAI_API_KEY`.

5. **Run the app:**
    ```bash
    streamlit run app.py
    ```

## Project structure

```
olap-app/
  app.py              # Main Streamlit application
  prompts.py          # System prompt and templates
  data_utils.py       # Load, cache, overview helpers
  requirements.txt
  .streamlit/
    config.toml       # Theme and server options
    secrets.toml.example
    secrets.toml      # Your API keys (do not commit)
  data/
    global_retail_sales.csv
    generate_dataset.py
  docs/
    README.md
    prompt_design.md
```

## Dataset

- **Global Retail Sales:** 10,000 transactions, Jan 2022–Dec 2024.
- **Dimensions:** order_date, year, quarter, month, month_name, region, country, category, subcategory, customer_segment.
- **Measures:** quantity, unit_price, revenue, cost, profit, profit_margin.
