"""
Generate the Global Retail Sales dataset for the OLAP BI Assistant.
Dataset: 10,000 transactions, Jan 2022 - Dec 2024.
"""
import pandas as pd
import numpy as np
from pathlib import Path

# Configuration from project guide
REGIONS = {
    "North America": ["United States", "Canada", "Mexico"],
    "Europe": ["United Kingdom", "Germany", "France", "Spain", "Italy"],
    "Asia Pacific": ["Japan", "Australia", "China", "India", "South Korea"],
    "Latin America": ["Brazil", "Argentina", "Chile", "Colombia"],
}

CATEGORIES = {
    "Electronics": ["Phones", "Computers", "Accessories", "Audio"],
    "Furniture": ["Chairs", "Tables", "Storage", "Desks"],
    "Office Supplies": ["Paper", "Pens", "Binders", "Labels"],
    "Clothing": ["Shirts", "Pants", "Jackets", "Accessories"],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def generate_dataset(n_records: int = 10_000, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    records = []

    for _ in range(n_records):
        # Random date in Jan 2022 - Dec 2024
        year = np.random.choice([2022, 2023, 2024])
        month = np.random.randint(1, 13)
        day = np.random.randint(1, 29)  # avoid month-end edge cases
        order_date = pd.Timestamp(year=year, month=month, day=day)

        region = np.random.choice(list(REGIONS.keys()))
        country = np.random.choice(REGIONS[region])

        category = np.random.choice(list(CATEGORIES.keys()))
        subcategory = np.random.choice(CATEGORIES[category])

        segment = np.random.choice(SEGMENTS)

        quantity = np.random.randint(1, 21)
        unit_price = round(np.random.uniform(10, 500), 2)
        revenue = round(quantity * unit_price, 2)
        cost_pct = np.random.uniform(0.5, 0.85)
        cost = round(revenue * cost_pct, 2)
        profit = round(revenue - cost, 2)
        profit_margin = round(profit / revenue * 100, 2) if revenue > 0 else 0

        records.append({
            "order_date": order_date.strftime("%Y-%m-%d"),
            "year": year,
            "quarter": (month - 1) // 3 + 1,
            "month": month,
            "month_name": MONTH_NAMES[month - 1],
            "region": region,
            "country": country,
            "category": category,
            "subcategory": subcategory,
            "customer_segment": segment,
            "quantity": quantity,
            "unit_price": unit_price,
            "revenue": revenue,
            "cost": cost,
            "profit": profit,
            "profit_margin": profit_margin,
        })

    return pd.DataFrame(records)


def main():
    out_dir = Path(__file__).resolve().parent
    out_path = out_dir / "global_retail_sales.csv"
    df = generate_dataset()
    df.to_csv(out_path, index=False)
    print(f"Generated {len(df)} rows -> {out_path}")
    return df


if __name__ == "__main__":
    main()
