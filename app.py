import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os

import queries
import chat_agent

# ──────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="TikTok Shop Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────
# Sidebar: date range
# ──────────────────────────────────────────────

min_date_str, max_date_str = queries.date_range()
min_date = datetime.strptime(min_date_str, "%Y-%m-%d").date()
max_date = datetime.strptime(max_date_str, "%Y-%m-%d").date()

st.sidebar.title("TikTok Shop Analytics")
st.sidebar.caption("E-commerce performance dashboard with AI-powered data exploration")
st.sidebar.markdown("---")

date_range = st.sidebar.date_input(
    "Date Range",
    value=(max_date - timedelta(days=30), max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = max_date - timedelta(days=30), max_date

start_str = start_date.strftime("%Y-%m-%d")
end_str = end_date.strftime("%Y-%m-%d")

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Data:** ~67K synthetic orders  \n"
    f"**Period:** {min_date_str} to {max_date_str}  \n"
    "**Source:** `generate_data.py`"
)

# Previous period for comparison
period_days = (end_date - start_date).days
prev_start = (start_date - timedelta(days=period_days)).strftime("%Y-%m-%d")
prev_end = (start_date - timedelta(days=1)).strftime("%Y-%m-%d")

# ──────────────────────────────────────────────
# Tabs
# ──────────────────────────────────────────────

tab1, tab2, tab3, tab4 = st.tabs([
    "Overview",
    "Trend Analysis & Attribution",
    "Creator & Merchant Performance",
    "AI Data Analyst",
])


def fmt_number(val, prefix="", suffix="", decimals=0):
    if val is None or pd.isna(val):
        return "N/A"
    if abs(val) >= 1_000_000:
        return f"{prefix}{val / 1_000_000:,.{decimals}f}M{suffix}"
    if abs(val) >= 1_000:
        return f"{prefix}{val / 1_000:,.{decimals}f}K{suffix}"
    return f"{prefix}{val:,.{decimals}f}{suffix}"


def delta_str(current, previous):
    if previous is None or previous == 0 or pd.isna(previous):
        return None
    pct = (current - previous) / abs(previous) * 100
    return f"{pct:+.1f}%"


# ════════════════════════════════════════════════
# TAB 1: Overview
# ════════════════════════════════════════════════

with tab1:
    st.header("Business Overview")

    current = queries.kpi_summary(start_str, end_str).iloc[0]
    prev = queries.kpi_summary(prev_start, prev_end).iloc[0]

    cols = st.columns(6)
    kpis = [
        ("GMV", current["gmv"], prev["gmv"], "$", "", 1),
        ("Orders", current["total_orders"], prev["total_orders"], "", "", 0),
        ("AOV", current["aov"], prev["aov"], "$", "", 2),
        ("Cancel Rate", current["cancel_rate"], prev["cancel_rate"], "", "%", 1),
        ("Active Creators", current["active_creators"], prev["active_creators"], "", "", 0),
        ("Active Merchants", current["active_merchants"], prev["active_merchants"], "", "", 0),
    ]

    for col, (label, cur_val, prev_val, prefix, suffix, dec) in zip(cols, kpis):
        with col:
            delta = delta_str(cur_val, prev_val)
            # For cancel rate, lower is better
            delta_color = "inverse" if label == "Cancel Rate" else "normal"
            st.metric(
                label=label,
                value=fmt_number(cur_val, prefix=prefix, suffix=suffix, decimals=dec),
                delta=delta,
                delta_color=delta_color,
            )

    st.markdown("---")

    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.subheader("Daily GMV Trend")
        daily = queries.gmv_daily(start_str, end_str)
        daily["date"] = pd.to_datetime(daily["date"])
        daily["gmv_7d_avg"] = daily["gmv"].rolling(7, min_periods=1).mean()

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily["date"], y=daily["gmv"],
            mode="lines", name="Daily GMV",
            line=dict(color="#00f2ea", width=1),
            opacity=0.5,
        ))
        fig.add_trace(go.Scatter(
            x=daily["date"], y=daily["gmv_7d_avg"],
            mode="lines", name="7-day Avg",
            line=dict(color="#ff0050", width=2.5),
        ))
        fig.update_layout(
            yaxis_title="GMV ($)",
            xaxis_title="",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=0, r=0, t=30, b=0),
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.subheader("Orders by Status")
        status_df = queries.orders_by_status(start_str, end_str)
        status_agg = status_df.groupby("status")["count"].sum().reset_index()
        color_map = {"completed": "#00f2ea", "cancelled": "#ff0050", "refunded": "#ffcc00"}
        fig2 = px.pie(
            status_agg, values="count", names="status",
            color="status", color_discrete_map=color_map,
            hole=0.4,
        )
        fig2.update_layout(margin=dict(l=0, r=0, t=30, b=0), height=350)
        st.plotly_chart(fig2, use_container_width=True)


# ════════════════════════════════════════════════
# TAB 2: Trend Analysis & Attribution
# ════════════════════════════════════════════════

with tab2:
    st.header("Trend Analysis & Attribution")

    metric_choice = st.selectbox(
        "Select Metric",
        ["GMV", "Orders", "AOV", "Completion Rate"],
        key="trend_metric",
    )
    metric_col_map = {"GMV": "gmv", "Orders": "orders", "AOV": "aov", "Completion Rate": "completion_rate"}
    metric_col = metric_col_map[metric_choice]

    series = queries.daily_metric_series(start_str, end_str)
    series["date"] = pd.to_datetime(series["date"])

    fig3 = px.line(
        series, x="date", y=metric_col,
        title=f"Daily {metric_choice}",
        labels={metric_col: metric_choice, "date": ""},
    )
    fig3.update_traces(line_color="#00f2ea", line_width=2)
    fig3.update_layout(margin=dict(l=0, r=0, t=40, b=0), height=350)
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Period-over-Period Attribution")
    st.caption(f"Comparing **{start_str} to {end_str}** vs previous period **{prev_start} to {prev_end}**")

    attr_col1, attr_col2, attr_col3 = st.columns(3)

    with attr_col1:
        st.markdown("**By Category**")
        cur_cat = queries.metric_by_category(start_str, end_str)
        prev_cat = queries.metric_by_category(prev_start, prev_end)
        merged = cur_cat.merge(prev_cat, on="category", suffixes=("_current", "_previous"), how="outer").fillna(0)
        val_col = "gmv" if metric_col in ("gmv", "aov") else "orders"
        merged["change"] = merged[f"{val_col}_current"] - merged[f"{val_col}_previous"]
        merged["change_pct"] = (merged["change"] / merged[f"{val_col}_previous"].replace(0, 1) * 100).round(1)
        display_df = merged[["category", f"{val_col}_current", f"{val_col}_previous", "change", "change_pct"]]
        display_df.columns = ["Category", "Current", "Previous", "Change", "Change %"]
        st.dataframe(display_df.sort_values("Change", ascending=False), hide_index=True, use_container_width=True)

    with attr_col2:
        st.markdown("**By Channel**")
        cur_ch = queries.metric_by_channel(start_str, end_str)
        prev_ch = queries.metric_by_channel(prev_start, prev_end)
        merged_ch = cur_ch.merge(prev_ch, on="channel", suffixes=("_current", "_previous"), how="outer").fillna(0)
        merged_ch["change"] = merged_ch[f"{val_col}_current"] - merged_ch[f"{val_col}_previous"]
        merged_ch["change_pct"] = (merged_ch["change"] / merged_ch[f"{val_col}_previous"].replace(0, 1) * 100).round(1)
        display_ch = merged_ch[["channel", f"{val_col}_current", f"{val_col}_previous", "change", "change_pct"]]
        display_ch.columns = ["Channel", "Current", "Previous", "Change", "Change %"]
        st.dataframe(display_ch.sort_values("Change", ascending=False), hide_index=True, use_container_width=True)

    with attr_col3:
        st.markdown("**By Region**")
        cur_reg = queries.metric_by_region(start_str, end_str)
        prev_reg = queries.metric_by_region(prev_start, prev_end)
        merged_reg = cur_reg.merge(prev_reg, on="region", suffixes=("_current", "_previous"), how="outer").fillna(0)
        merged_reg["change"] = merged_reg[f"{val_col}_current"] - merged_reg[f"{val_col}_previous"]
        merged_reg["change_pct"] = (merged_reg["change"] / merged_reg[f"{val_col}_previous"].replace(0, 1) * 100).round(1)
        display_reg = merged_reg[["region", f"{val_col}_current", f"{val_col}_previous", "change", "change_pct"]]
        display_reg.columns = ["Region", "Current", "Previous", "Change", "Change %"]
        st.dataframe(display_reg.sort_values("Change", ascending=False), hide_index=True, use_container_width=True)


# ════════════════════════════════════════════════
# TAB 3: Creator & Merchant Performance
# ════════════════════════════════════════════════

with tab3:
    st.header("Creator & Merchant Performance")

    perf_col1, perf_col2 = st.columns(2)

    with perf_col1:
        st.subheader("Top 10 Creators by GMV")
        top_c = queries.top_creators(start_str, end_str)
        fig_c = px.bar(
            top_c, x="gmv", y="name", orientation="h",
            color="category",
            labels={"gmv": "GMV ($)", "name": "Creator"},
        )
        fig_c.update_layout(yaxis=dict(autorange="reversed"), margin=dict(l=0, r=0, t=10, b=0), height=400)
        st.plotly_chart(fig_c, use_container_width=True)

    with perf_col2:
        st.subheader("Top 10 Merchants by GMV")
        top_m = queries.top_merchants(start_str, end_str)
        fig_m = px.bar(
            top_m, x="gmv", y="name", orientation="h",
            color="region",
            labels={"gmv": "GMV ($)", "name": "Merchant"},
        )
        fig_m.update_layout(yaxis=dict(autorange="reversed"), margin=dict(l=0, r=0, t=10, b=0), height=400)
        st.plotly_chart(fig_m, use_container_width=True)

    st.markdown("---")

    split_col, scatter_col = st.columns(2)

    with split_col:
        st.subheader("Creator-driven vs Organic Sales")
        channel = queries.creator_vs_organic(start_str, end_str)
        fig_ch = px.pie(
            channel, values="gmv", names="channel",
            color="channel",
            color_discrete_map={"Creator-driven": "#00f2ea", "Organic": "#ff0050"},
            hole=0.4,
        )
        fig_ch.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=350)
        st.plotly_chart(fig_ch, use_container_width=True)

    with scatter_col:
        st.subheader("Follower Count vs GMV Driven")
        scatter_data = queries.creator_scatter(start_str, end_str)
        fig_sc = px.scatter(
            scatter_data, x="follower_count", y="gmv",
            size="orders", color="category",
            hover_name="name",
            labels={"follower_count": "Followers", "gmv": "GMV ($)"},
            log_x=True,
        )
        fig_sc.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=350)
        st.plotly_chart(fig_sc, use_container_width=True)


# ════════════════════════════════════════════════
# TAB 4: AI Data Analyst
# ════════════════════════════════════════════════

with tab4:
    st.header("AI Data Analyst")
    st.caption("Ask questions about the data in plain English. Powered by GPT-4o-mini.")

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        try:
            from dotenv import load_dotenv
            load_dotenv()
            api_key = os.environ.get("OPENAI_API_KEY", "")
        except ImportError:
            pass

    if not api_key:
        api_key = st.text_input("Enter your OpenAI API Key", type="password", key="api_key_input")

    if not api_key:
        st.info("Please set your OpenAI API key in a `.env` file or enter it above to use the AI analyst.")
    else:
        example_questions = [
            "Which category grew the fastest last month?",
            "Who are the top 5 creators by revenue?",
            "What is the average order value by region?",
            "How does weekend GMV compare to weekday GMV?",
            "Which merchants have the highest cancellation rate?",
        ]

        st.markdown("**Try an example:**")
        example_cols = st.columns(len(example_questions))
        selected_example = None
        for i, (col, q) in enumerate(zip(example_cols, example_questions)):
            with col:
                if st.button(q, key=f"example_{i}", use_container_width=True):
                    selected_example = q

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("sql"):
                    with st.expander("Show SQL"):
                        st.code(msg["sql"], language="sql")
                if msg.get("results") is not None:
                    st.dataframe(msg["results"], hide_index=True, use_container_width=True)

        prompt = st.chat_input("Ask a question about the data...")
        if selected_example:
            prompt = selected_example

        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    conv_history = [
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state.chat_history[:-1]
                    ]
                    result = chat_agent.ask(prompt, api_key, conv_history)

                if result["error"]:
                    st.error(result["error"])
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": f"Error: {result['error']}",
                    })
                else:
                    with st.expander("Show SQL"):
                        st.code(result["sql"], language="sql")

                    if result["results"] is not None and not result["results"].empty:
                        st.dataframe(result["results"], hide_index=True, use_container_width=True)

                    st.markdown(result["summary"])

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": result["summary"],
                        "sql": result["sql"],
                        "results": result["results"],
                    })
