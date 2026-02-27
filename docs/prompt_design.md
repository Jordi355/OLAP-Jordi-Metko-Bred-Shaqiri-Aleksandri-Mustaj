# Prompt engineering approach (Tier 2)

## Goal

The system prompt shapes the LLM into an OLAP-aware BI assistant that:

1. Understands the Global Retail Sales schema (dimensions, measures, hierarchies).
2. Maps natural language to the five required operations: Slice, Dice, Group & Summarize, Drill-Down, Compare.
3. Responds with clear text and, when useful, pandas code the app can run to show tables or charts.

## System prompt strategy

- **Schema injection:** The system prompt is built at runtime with `build_system_prompt(overview)`, so the model always sees current dimensions, measures, regions, categories, and date range. This reduces hallucination of column names or values.
- **Explicit OLAP vocabulary:** The prompt lists the five operations with short definitions and example queries so the model classifies the user intent consistently.
- **Output format:** We ask for:
  - Concise language and correct measure/dimension names.
  - Optional ```python ... ``` block that uses a single `df` (the full dataset). The app executes this in a sandbox and displays the resulting DataFrame if the code assigns it to `result` or `df_out`.
- **Follow-ups:** We ask for 1–2 suggested follow-up questions to improve conversation flow.

## User message

We send the raw user question and optionally a small sample (e.g. first 3 rows) of the dataset so the model can see value types and column names. This is built in `build_user_message()`.

## Limitations

- The model may sometimes produce code that errors (wrong column names, syntax). The app catches execution errors and falls back to showing only the text response.
- No tool use or function calling: the model responds in one turn with text and optional code. Tier 3 would use agents and a planner for multi-step analysis.
