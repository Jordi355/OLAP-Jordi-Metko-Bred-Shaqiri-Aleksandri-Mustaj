# OLAP BI Assistant — Project Description (Detailed)

This document describes the **OLAP BI Assistant** project in full: architecture, data flow, components, configuration, and how every piece fits together.

---

## 1. Project overview

### What it is

The **OLAP BI Assistant** is a **Tier 2 (Builder)** capstone: a Streamlit web application that acts as a Business Intelligence assistant. Users ask questions in natural language about a **Global Retail Sales** dataset; the app uses an **OpenAI LLM** to interpret the question, explain the answer, and optionally generate **pandas code** that the app runs to show tables or support the answer.

### Core idea

- **OLAP** (Online Analytical Processing) thinking: slice, dice, group, drill-down, compare.
- **Natural language → analysis**: no SQL or pandas required from the user.
- **Single-turn chat**: user asks → LLM responds with text + optional code → app runs code and shows result.

### Tech stack

| Layer        | Technology |
|-------------|------------|
| UI          | Streamlit (chat interface, sidebar, dataframes) |
| Data        | pandas (CSV load, in-memory analytics) |
| LLM         | OpenAI API (Chat Completions; default model: `gpt-3.5-turbo`) |
| Config      | `.env` (optional), `.streamlit/secrets.toml`, `.streamlit/config.toml` |
| Dataset     | Generated CSV via `data/generate_dataset.py` |

---

## 2. High-level architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Streamlit app (app.py)                          │
├─────────────────────────────────────────────────────────────────────────┤
│  Page load                                                              │
│    → get_data() [cached] → load_data() → CSV → DataFrame                │
│    → get_overview(df) → dimensions, measures, regions, categories, etc.  │
│    → get_openai_api_key() from .env or st.secrets                        │
├─────────────────────────────────────────────────────────────────────────┤
│  Sidebar                                                                 │
│    → Renders overview (rows, date range, dimensions, measures, regions,  │
│       categories) + example queries                                     │
├─────────────────────────────────────────────────────────────────────────┤
│  Chat                                                                    │
│    User types question                                                   │
│      → build_system_prompt(overview)  (prompts.py)                      │
│      → build_user_message(prompt, sample_df)  (prompts.py)              │
│      → call_llm(system, user_msg, api_key)  → OpenAI API                │
│      → extract_and_run_python(response, df)  → run ```python``` block   │
│      → Display: markdown + optional dataframe from result/df_out        │
│      → Append to st.session_state.messages                               │
└─────────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  data_utils.py          prompts.py           data/                      │
│  - load_data()          - build_system_prompt()   - generate_dataset.py │
│  - get_overview()       - build_user_message()    - global_retail_*.csv │
│  - DIMENSIONS, MEASURES                                                   │
└─────────────────────────────────────────────────────────────────────────┘
```

- **Entry point:** `streamlit run app.py`.
- **State:** Chat history lives in `st.session_state.messages`; data load is cached with `@st.cache_data`.
- **No backend server:** Streamlit runs the script on each interaction; the CSV and API key are used in-process.

---

## 3. Dataset: Global Retail Sales

### Purpose

A single, self-contained CSV that mimics a **star-schema-style** analytical dataset: clear **dimensions** (attributes to filter and group by) and **measures** (numeric values to aggregate).

### Location and creation

- **Path:** `data/global_retail_sales.csv`.
- **Creation:** Run `python data/generate_dataset.py`. This creates **10,000 rows** (configurable in code via `n_records`).
- If the file is missing, `load_data()` in `data_utils.py` raises `FileNotFoundError` with instructions to run the generator.

### Schema

**Dimensions** (categorical / temporal; used for slicing, dicing, grouping, drill-down):

| Column           | Type     | Description |
|------------------|----------|-------------|
| `order_date`     | datetime | Transaction date (YYYY-MM-DD) |
| `year`           | int      | 2022, 2023, 2024 |
| `quarter`        | int      | 1–4 |
| `month`          | int      | 1–12 |
| `month_name`     | str      | January … December |
| `region`         | str      | North America, Europe, Asia Pacific, Latin America |
| `country`        | str      | Country within region (e.g. United States, Germany) |
| `category`       | str      | Electronics, Furniture, Office Supplies, Clothing |
| `subcategory`    | str      | e.g. Phones, Chairs, Paper, Shirts |
| `customer_segment` | str   | Consumer, Corporate, Home Office |

**Measures** (numeric; used for sums, averages, comparisons):

| Column         | Type  | Description |
|----------------|-------|-------------|
| `quantity`     | int   | Units sold |
| `unit_price`   | float | Price per unit |
| `revenue`      | float | quantity × unit_price |
| `cost`         | float | Cost of goods |
| `profit`       | float | revenue − cost |
| `profit_margin`| float | (profit / revenue) × 100 |

### Date range

- **From:** 2022-01-01 (Jan 2022).  
- **To:** 2024-12-31 (Dec 2024).  
- Dates are random within that range; month/day are bounded (e.g. day 1–28) to avoid month-end edge cases.

### Generation logic (`data/generate_dataset.py`)

- **Seed:** `np.random.seed(42)` for reproducibility.
- For each of the 10,000 rows:
  - **Date:** Random `year` in {2022, 2023, 2024}, random `month` 1–12, random `day` 1–28; then `order_date`, `year`, `quarter`, `month`, `month_name` are set.
  - **Geography:** `region` chosen uniformly from the four regions; `country` chosen from a fixed list per region (e.g. North America → US, Canada, Mexico).
  - **Product:** `category` and `subcategory` from fixed hierarchies (e.g. Electronics → Phones, Computers, Accessories, Audio).
  - **Segment:** `customer_segment` from Consumer, Corporate, Home Office.
  - **Measures:** `quantity` 1–20, `unit_price` 10–500; `revenue = quantity * unit_price`; `cost` as a random fraction of revenue (50–85%); `profit = revenue - cost`; `profit_margin = (profit/revenue)*100`.
- Output: one CSV with headers, no index. No external APIs or files.

### Loading and overview (`data_utils.py`)

- **`load_data()`:** Reads `data/global_retail_sales.csv`, converts `order_date` to `pd.to_datetime`, returns a single DataFrame. Called only from the cached `get_data()` in `app.py`.
- **`get_overview(df)`:** Returns a dictionary used by the UI and by the system prompt:
  - `rows`, `columns`, `date_range` (min–max order_date), `dimensions`, `measures` (filtered to columns that exist), `regions`, `categories`, `segments` (sorted unique values).
- **`DIMENSIONS` / `MEASURES`:** Hard-coded lists so the app and prompts stay aligned with the schema.

---

## 4. Application flow (step by step)

### 4.1 Startup and page config

- **`st.set_page_config`:** Title “OLAP BI Assistant”, icon “📊”, layout “wide”.
- **Environment:** If `.env` exists at project root, `dotenv.load_dotenv()` is called (optional; `python-dotenv` may be missing).

### 4.2 Data loading (cached)

- **`get_data()`** is decorated with `@st.cache_data`. First call runs `load_data()` and caches the DataFrame; later calls return the same object. Cache is keyed by function identity (no arguments).
- If the CSV is missing, `load_data()` raises `FileNotFoundError`; `app.py` catches it, shows `st.error(str(e))`, and returns (no chat).

### 4.3 API key resolution

- **`get_openai_api_key()`:**  
  1. `os.getenv("OPENAI_API_KEY")` (from `.env` or shell).  
  2. Else `st.secrets.get("OPENAI_API_KEY")`.  
  Returns the first non-empty string, or `None`. If `None`, the app still runs but shows a warning and the “assistant” responds with “Configure an API key to get answers.”

### 4.4 Sidebar

- **Dataset overview:** Rows, date range, dimensions, measures, regions, categories (from `get_overview(df)`).
- **Example queries:** Fixed list of five example questions (one per OLAP operation) as captions.

### 4.5 Chat state

- **`st.session_state.messages`:** List of `{"role": "user"|"assistant", "content": str, "table": DataFrame|None}`. Initialized to `[]` if missing.
- **Rendering:** For each message, the app shows `st.chat_message(role)`, renders `content` as markdown, and if `table` is not `None`, shows `st.dataframe(table)`.

### 4.6 User input and one-turn response

1. **Input:** `st.chat_input(...)` yields the user’s question (e.g. “Total revenue by region”).
2. **Append user message** to `st.session_state.messages` and display it.
3. **Build prompts:**
   - **System:** `build_system_prompt(overview)` — includes schema, OLAP operations, response format, rules.
   - **User:** `build_user_message(prompt, sample)` — user question + optional first 3 rows of `df` as string.
4. **LLM call:** `call_llm(system, user_msg, api_key)` → single Chat Completions request; returns the assistant’s text (or an error string).
5. **Code extraction and execution:** `extract_and_run_python(response, df)`:
   - Finds the first ` ```python ... ``` ` block in the response.
   - Runs it in a restricted scope: only `pd` and `df` are provided; code is `exec()`’d with `df` in the local dict.
   - Looks for a variable named `result` or `df_out`; if it’s a DataFrame, that is returned as the “result table.”
   - If execution fails, the original response is kept and no table is returned.
6. **Display:** Markdown (with the code block replaced by “[Chart/table generated below]” when a table is shown) + optional `st.dataframe(result_df)`.
7. **Append assistant message** to `st.session_state.messages` (content + optional table).

So: **one user message → one LLM call → one assistant message (text + optional table).** There is no multi-turn context sent to the API (each request is system + single user message).

---

## 5. LLM integration and prompts

### 5.1 API call (`app.py`)

- **Client:** `openai.OpenAI(api_key=api_key)`.
- **Model:** `st.secrets.get("OPENAI_MODEL")` or `os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")`.
- **Request:** `client.chat.completions.create` with:
  - `messages`: `[{"role": "system", "content": system}, {"role": "user", "content": user_msg}]`
  - `max_tokens=2000`
- **Response:** `r.choices[0].message.content` stripped; on exception, returns `"**API Error:** " + str(e)`.

### 5.2 System prompt (`prompts.build_system_prompt(overview)`)

The system prompt is **built at runtime** so the model always sees:

- Row count, date range, list of dimensions, measures, regions, categories, customer segments.
- **Five OLAP operations** with short definitions and examples:
  1. **Slice** — one dimension value (e.g. “Show only 2024 data”).
  2. **Dice** — multiple dimensions (e.g. “Electronics in Europe”).
  3. **Group & Summarize** — aggregate by dimensions (e.g. “Total revenue by region”).
  4. **Drill-Down** — break summary into detail (e.g. “Break down Q4 by month”).
  5. **Compare** — compare across time or segments (e.g. “Compare 2023 vs 2024”).

Then:

- **Response format:** Clear language; use real column names; optional ` ```python ... ``` ` block using a single `df`; end with 1–2 suggested follow-up questions.
- **Rules:** Only existing columns; use year/quarter/month/month_name for time; be precise (e.g. 2024 ⇒ year == 2024); if ambiguous, state assumption and proceed.

This reduces hallucination of column names or values by injecting the actual schema and enumerations.

### 5.3 User message (`prompts.build_user_message(user_query, sample_data)`)

- **Content:** `"User question: " + user_query` and, if `sample_data` is non-empty, a line like `"Sample of available data (first rows):"` plus the stringified sample (in `app.py`, `df.head(3).to_string()`).
- The sample gives the model a concrete view of column names and value types.

---

## 6. Code execution sandbox

### 6.1 Extraction (`extract_and_run_python`)

- **Regex:** `re.search(r"```python\s*(.*?)```", response, re.DOTALL | re.IGNORECASE)` to get the first Python block.
- If none: returns `(response, None)` (no table).
- **Clean response:** The same response string with that block replaced by `"[Chart/table generated below]"` so the user sees a placeholder instead of raw code.

### 6.2 Execution

- **Scope:** `exec(code, {"pd": pd}, local)` where `local` is pre-populated with `df` and `pd`. So the code can use `df` and `pd` only; no file system, no network, no other globals.
- **Result:** After `exec`, the code may assign to `result` or `df_out`. The function returns `local.get("result") or local.get("df_out")` if it’s a DataFrame; otherwise `None`.
- **Errors:** Any exception during `exec` is caught; the function then returns `(response, None)` (original text, no table). The UI does not show the traceback to the user.

### 6.3 Security note

The sandbox is minimal: only `pd` and `df` in scope. It prevents obvious file/network access but is not a hardened sandbox; malicious or buggy code could still consume memory or CPU. Suitable for trusted environments (e.g. local or internal use).

---

## 7. Configuration

### 7.1 API key and model

- **Primary:** `.streamlit/secrets.toml` (not committed; see `.streamlit/secrets.toml.example`):
  - `OPENAI_API_KEY = "sk-..."`
  - `OPENAI_MODEL = "gpt-3.5-turbo"` (optional).
- **Fallback:** Root `.env` with `OPENAI_API_KEY` and optional `OPENAI_MODEL`. Loaded only if `.env` exists and `dotenv` is available.

### 7.2 Streamlit UI

- **`.streamlit/config.toml`:**
  - Theme: primary color, background, secondary background, text color, font.
  - Server: `headless = true` (for deployment).

### 7.3 Data path

- **CSV path:** In `data_utils.py`, `DATA_DIR = Path(__file__).resolve().parent / "data"`, `CSV_PATH = DATA_DIR / "global_retail_sales.csv"`. So the CSV must live in the `data/` directory next to the project root.

---

## 8. Error handling and edge cases

- **Missing CSV:** `load_data()` raises `FileNotFoundError`; app shows error and exits main flow.
- **Missing API key:** Warning in UI; assistant message is the “Configure an API key” text.
- **API failure:** `call_llm` catches exceptions and returns `"**API Error:** " + message`; that string is shown as markdown.
- **Code block execution failure:** `extract_and_run_python` catches; original LLM response is shown, no table.
- **No code block / no `result` or `df_out`:** Only markdown is shown; `table` is `None`.
- **Empty DataFrame from code:** Treated as “no table” (`if result_df is not None and not result_df.empty`).

---

## 9. File-by-file summary

| File | Role |
|------|------|
| **app.py** | Entry point; page config; cached data load; API key resolution; sidebar; chat loop; LLM call; code extract/run; message state. |
| **data_utils.py** | `DATA_DIR`, `CSV_PATH`, `DIMENSIONS`, `MEASURES`; `load_data()`; `get_overview()`; placeholder `run_query()` for future use. |
| **prompts.py** | `build_system_prompt(overview)` and `build_user_message(user_query, sample_data)` for LLM. |
| **data/generate_dataset.py** | Generates 10k-row CSV with regions, categories, segments, dates, and measures; writes `data/global_retail_sales.csv`. |
| **requirements.txt** | streamlit, pandas, openai, python-dotenv (min versions). |
| **.streamlit/config.toml** | Theme and server options. |
| **.streamlit/secrets.toml.example** | Template for API key (and optional model). |
| **.streamlit/secrets.toml** | Actual secrets (gitignored). |
| **.env** | Optional env vars (gitignored). |
| **docs/README.md** | User-facing setup, features, OLAP examples, project structure, dataset summary. |
| **docs/prompt_design.md** | Prompt strategy, schema injection, output format, limitations. |
| **docs/PROJECT_DESCRIPTION.md** | This document. |

---

## 10. OLAP operations (mapping to UX)

| Operation | Meaning | Example user query | How the LLM handles it |
|-----------|--------|---------------------|-------------------------|
| **Slice** | Restrict to one value on one dimension | “Show only 2024 data” | Filter `df[df['year']==2024]` and/or describe. |
| **Dice** | Restrict on several dimensions | “Electronics in Europe” | Filter category + region; optional code. |
| **Group & Summarize** | Aggregate measures by dimensions | “Total revenue by region” | `df.groupby('region')['revenue'].sum()`; table + text. |
| **Drill-Down** | Move from coarse to fine (e.g. year → quarter → month) | “Break down Q4 by month” | Filter Q4, then group by month; optional code. |
| **Compare** | Side-by-side or delta across segments/time | “Compare 2023 vs 2024” | Group by year, compare measures; optional code. |

The model is instructed to use these terms and to produce pandas that matches these patterns when a table is useful.

---

## 11. Limitations and possible extensions

- **Single turn:** No conversation history is sent to the API; each request is independent. Tier 3 could add multi-turn context or an agent/planner.
- **No tool use / function calling:** The model returns text + optional code in one shot; no structured tools or multi-step planning.
- **Code reliability:** Generated code can have wrong column names or syntax; the app falls back to text-only on execution error.
- **Sandbox:** Execution is restricted but not fully hardened; suitable for trusted use only.
- **Data scope:** Only the one CSV; no other data sources or live DB.
- **`.gitignore`:** `*.csv` is ignored except `data/global_retail_sales.csv` (so the generated file can be committed if desired).

---

## 12. Quick reference: run and develop

```bash
# Setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python data/generate_dataset.py
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # add OPENAI_API_KEY

# Run
streamlit run app.py
```

- **Data:** One CSV, 10k rows, Jan 2022–Dec 2024, loaded once and cached.
- **Chat:** One question → one LLM call → text + optional pandas table.
- **Config:** API key (and optional model) via `.env` or `.streamlit/secrets.toml`.

This document, together with **docs/README.md** (setup and features) and **docs/prompt_design.md** (prompt strategy), gives a complete picture of how the OLAP BI Assistant project works end to end.
