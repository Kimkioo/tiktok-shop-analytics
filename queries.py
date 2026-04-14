"""All SQL queries powering the dashboard, returned as DataFrames."""

from db import run_query


# ──────────────────────────────────────────────
# Overview KPIs
# ──────────────────────────────────────────────

def kpi_summary(start_date: str, end_date: str):
    return run_query("""
        SELECT
            SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS total_orders,
            AVG(CASE WHEN status = 'completed' THEN total_amount END) AS aov,
            ROUND(100.0 * SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS cancel_rate,
            COUNT(DISTINCT creator_id) AS active_creators,
            COUNT(DISTINCT p.merchant_id) AS active_merchants
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.order_date BETWEEN ? AND ?
    """, (start_date, end_date))


def gmv_daily(start_date: str, end_date: str):
    return run_query("""
        SELECT
            order_date AS date,
            SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders
        WHERE order_date BETWEEN ? AND ?
        GROUP BY order_date
        ORDER BY order_date
    """, (start_date, end_date))


def orders_by_status(start_date: str, end_date: str):
    return run_query("""
        SELECT
            order_date AS date,
            status,
            COUNT(*) AS count
        FROM orders
        WHERE order_date BETWEEN ? AND ?
        GROUP BY order_date, status
        ORDER BY order_date
    """, (start_date, end_date))


# ──────────────────────────────────────────────
# Trend Analysis & Attribution
# ──────────────────────────────────────────────

def metric_by_category(start_date: str, end_date: str):
    return run_query("""
        SELECT
            p.category,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders,
            AVG(CASE WHEN o.status = 'completed' THEN o.total_amount END) AS aov
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY p.category
        ORDER BY gmv DESC
    """, (start_date, end_date))


def metric_by_channel(start_date: str, end_date: str):
    return run_query("""
        SELECT
            CASE WHEN o.creator_id IS NOT NULL THEN 'Creator-driven' ELSE 'Organic' END AS channel,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders o
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY channel
    """, (start_date, end_date))


def metric_by_region(start_date: str, end_date: str):
    return run_query("""
        SELECT
            m.region,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders o
        JOIN products p ON o.product_id = p.id
        JOIN merchants m ON p.merchant_id = m.id
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY m.region
        ORDER BY gmv DESC
    """, (start_date, end_date))


def daily_metric_series(start_date: str, end_date: str):
    return run_query("""
        SELECT
            o.order_date AS date,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders,
            AVG(CASE WHEN o.status = 'completed' THEN o.total_amount END) AS aov,
            ROUND(100.0 * SUM(CASE WHEN o.status = 'completed' THEN 1 ELSE 0 END) / COUNT(*), 1) AS completion_rate
        FROM orders o
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY o.order_date
        ORDER BY o.order_date
    """, (start_date, end_date))


# ──────────────────────────────────────────────
# Creator & Merchant Performance
# ──────────────────────────────────────────────

def top_creators(start_date: str, end_date: str, limit: int = 10):
    return run_query(f"""
        SELECT
            c.name,
            c.follower_count,
            c.category,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders o
        JOIN creators c ON o.creator_id = c.id
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY c.id
        ORDER BY gmv DESC
        LIMIT {limit}
    """, (start_date, end_date))


def top_merchants(start_date: str, end_date: str, limit: int = 10):
    return run_query(f"""
        SELECT
            m.name,
            m.category,
            m.region,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders o
        JOIN products p ON o.product_id = p.id
        JOIN merchants m ON p.merchant_id = m.id
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY m.id
        ORDER BY gmv DESC
        LIMIT {limit}
    """, (start_date, end_date))


def creator_vs_organic(start_date: str, end_date: str):
    return run_query("""
        SELECT
            CASE WHEN creator_id IS NOT NULL THEN 'Creator-driven' ELSE 'Organic' END AS channel,
            SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders
        WHERE order_date BETWEEN ? AND ?
        GROUP BY channel
    """, (start_date, end_date))


def creator_scatter(start_date: str, end_date: str):
    return run_query("""
        SELECT
            c.name,
            c.follower_count,
            c.category,
            SUM(CASE WHEN o.status = 'completed' THEN o.total_amount ELSE 0 END) AS gmv,
            COUNT(*) AS orders
        FROM orders o
        JOIN creators c ON o.creator_id = c.id
        WHERE o.order_date BETWEEN ? AND ?
        GROUP BY c.id
    """, (start_date, end_date))


# ──────────────────────────────────────────────
# Date range helpers
# ──────────────────────────────────────────────

def date_range():
    df = run_query("SELECT MIN(order_date) AS min_date, MAX(order_date) AS max_date FROM orders")
    return df["min_date"].iloc[0], df["max_date"].iloc[0]
