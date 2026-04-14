# TikTok Shop Analytics Dashboard

A full-stack e-commerce analytics platform built to measure business performance, identify trends, and surface actionable insights for TikTok Shop -- powered by Python, SQL, interactive visualizations, and an AI data analyst you can talk to in plain English.

![Overview Dashboard](screenshots/01_overview.png)

---

## What This Project Does

TikTok Shop connects creators and merchants to millions of buyers. This dashboard simulates that ecosystem with **67,000+ orders** across **50 creators**, **30 merchants**, and **133 products** spanning 6 months of data -- then provides the analytics layer an operations team would actually use:

1. **Business Overview** -- Real-time KPIs (GMV, order volume, AOV, cancellation rates) with period-over-period comparisons
2. **Trend Analysis & Attribution** -- When a metric moves, the dashboard explains *why* by decomposing changes across categories, channels, and regions
3. **Creator & Merchant Performance** -- Rankings, creator-driven vs organic sales mix, and the relationship between follower count and revenue
4. **AI Data Analyst** -- A GPT-powered chat interface where you ask questions in plain English and get auto-generated SQL, query results, and a written summary

---

## Dashboard

### Business Overview

KPI cards with period-over-period deltas, daily GMV trend with 7-day moving average, and order status breakdown.

![Overview](screenshots/01_overview.png)

### Trend Analysis & Attribution

Select any metric and time range. The attribution tables automatically decompose changes by category, channel (creator vs organic), and region -- answering "what drove this change?"

![Trend Analysis](screenshots/02_trends.png)

### Creator & Merchant Performance

Top performers ranked by GMV, creator-driven vs organic revenue split, and a scatter analysis of follower count vs GMV to identify high-efficiency creators.

![Performance](screenshots/03_performance.png)

### AI Data Analyst

Ask questions like *"Which category grew fastest last month?"* or *"What is the cancellation rate by region?"* -- GPT-4o-mini generates the SQL, runs it, and explains the results.

![AI Analyst](screenshots/04_ai_analyst.png)

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Dashboard | **Streamlit** | Fastest path from Python to interactive web app |
| Database | **SQLite** | Zero-config, portable, all metrics computed via SQL |
| Visualization | **Plotly** | Interactive charts with hover, zoom, and export |
| AI | **OpenAI GPT-4o-mini** | Natural language to SQL generation + result summarization |
| Data | **NumPy / Pandas** | Synthetic data generation with realistic distributions |

---

## Quick Start

```bash
# Clone and set up
git clone <repo-url> && cd "Tiktok Data analytics"
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set your OpenAI API key (required for the AI analyst tab only)
echo "OPENAI_API_KEY=sk-your-key-here" > .env

# Generate the synthetic dataset (67K orders, takes ~3 seconds)
python generate_data.py

# Launch
streamlit run app.py
```

Opens at `http://localhost:8501`. The first three tabs work without an API key -- only the AI Data Analyst tab requires OpenAI.

---

## Data Model

Five tables representing a simplified TikTok Shop ecosystem:

```
creators (50)        merchants (30)        products (133)
 - id                 - id                  - id
 - name               - name                - merchant_id (FK)
 - follower_count      - category            - name
 - category            - join_date           - category
 - join_date           - region              - price
                                             - listed_date

orders (67,041)                             daily_traffic (164 days)
 - id                                       - date
 - product_id (FK)                           - page_views
 - creator_id (FK, nullable)                 - unique_visitors
 - customer_id                               - sessions
 - quantity
 - total_amount
 - order_date
 - status (completed/cancelled/refunded)
```

Data spans **Nov 2025 - Apr 2026** with realistic patterns: Black Friday/holiday spikes, weekend boosts, a New Year dip, Valentine's Day surge, and a gradual growth trend. Seeded with `numpy` for full reproducibility.

---

## Project Structure

```
├── app.py              # Streamlit dashboard (entry point)
├── generate_data.py    # Synthetic data generator
├── db.py               # SQLite connection + schema introspection
├── queries.py          # All SQL queries as Python functions
├── chat_agent.py       # AI chat agent (OpenAI → SQL → results → summary)
├── requirements.txt    # Python dependencies
├── screenshots/        # Dashboard screenshots
└── .env                # API key (gitignored)
```

---

## How the AI Analyst Works

```
User: "Which category grew the fastest last month?"
                    │
                    ▼
    ┌───────────────────────────────┐
    │  System prompt with DB schema │
    │  + user question              │
    └──────────────┬────────────────┘
                   │
                   ▼
           ┌──────────────┐
           │  GPT-4o-mini │
           └──────┬───────┘
                  │
                  ▼
    ┌─────────────────────────────┐
    │ Generated SQL (SELECT only) │
    └──────────────┬──────────────┘
                   │
                   ▼
         ┌──────────────────┐
         │  Execute on SQLite │
         └────────┬─────────┘
                  │
                  ▼
    ┌──────────────────────────────────┐
    │ Results table + plain English    │
    │ summary with key insights        │
    └──────────────────────────────────┘
```

Safety: Only `SELECT` queries are executed. The system prompt enforces SQL generation rules, and a server-side guard rejects anything that isn't a SELECT.

---

## Key SQL Queries

Every metric in the dashboard is computed via SQL rather than pandas, demonstrating SQL fluency. Examples from `queries.py`:

**GMV with period-over-period comparison:**
```sql
SELECT
    SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END) AS gmv,
    COUNT(*) AS total_orders,
    AVG(CASE WHEN status = 'completed' THEN total_amount END) AS aov,
    ROUND(100.0 * SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS cancel_rate
FROM orders
WHERE order_date BETWEEN ? AND ?
```

**Attribution by category:**
```sql
SELECT
    p.category,
    SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
    COUNT(*) AS orders
FROM orders o
JOIN products p ON o.product_id = p.id
WHERE o.order_date BETWEEN ? AND ?
GROUP BY p.category
ORDER BY gmv DESC
```

---

## License

MIT
