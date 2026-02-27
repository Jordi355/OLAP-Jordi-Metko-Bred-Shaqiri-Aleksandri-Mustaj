# OLAP BI Assistant (Tier 2)

A Streamlit Business Intelligence application that lets users analyze the Global Retail Sales dataset using natural language. Built for the OLAP Assistant capstone — **Tier 2: Builder**.

## Quick start

```bash
pip install -r requirements.txt
python data/generate_dataset.py
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # add your OPENAI_API_KEY
streamlit run app.py
```

See **docs/README.md** for full setup, project structure, and OLAP operations.
