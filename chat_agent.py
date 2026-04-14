"""AI Data Analyst: natural language -> SQL -> results -> explanation."""

import json
import re
from openai import OpenAI
from db import get_schema, get_connection


SYSTEM_PROMPT = """You are a data analyst for TikTok Shop. You help answer business questions by writing SQL queries against a SQLite database.

Here is the database schema:

{schema}

Important rules:
- Write ONLY SELECT queries. Never write INSERT, UPDATE, DELETE, DROP, or ALTER.
- Use SQLite syntax (e.g., strftime for dates, || for string concatenation).
- When calculating GMV, only include orders with status = 'completed'.
- order_date is stored as TEXT in 'YYYY-MM-DD' format.
- creator_id in orders is NULL for organic (non-creator-driven) sales.
- Always alias computed columns with readable names.
- Keep queries efficient — avoid unnecessary subqueries.

Respond with a JSON object containing exactly two keys:
- "sql": the SQL SELECT query to answer the question
- "explanation": a brief one-sentence explanation of what the query does

Example response:
{{"sql": "SELECT p.category, SUM(o.total_amount) AS gmv FROM orders o JOIN products p ON o.product_id = p.id WHERE o.status = 'completed' GROUP BY p.category ORDER BY gmv DESC", "explanation": "Calculates total GMV by product category, sorted from highest to lowest."}}
"""

SUMMARY_PROMPT = """You are a data analyst for TikTok Shop. Given the user's question and the query results below, provide a clear, concise summary in 2-3 sentences. Highlight the key insight and any actionable takeaway.

Question: {question}

Results:
{results}
"""


def parse_llm_response(text: str) -> dict:
    """Extract JSON from the LLM response, handling markdown code fences."""
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        raise ValueError(f"Could not parse JSON from response: {text[:200]}")


def ask(question: str, api_key: str, conversation_history: list | None = None) -> dict:
    """
    Takes a natural language question, generates SQL via GPT, executes it,
    and returns a summary.

    Returns dict with keys: sql, explanation, results (DataFrame), summary, error
    """
    client = OpenAI(api_key=api_key)
    schema = get_schema()

    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(schema=schema)}]
    if conversation_history:
        messages.extend(conversation_history)
    messages.append({"role": "user", "content": question})

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0,
            max_tokens=1000,
        )
        raw = response.choices[0].message.content
        parsed = parse_llm_response(raw)
        sql = parsed["sql"].strip()
        explanation = parsed.get("explanation", "")
    except Exception as e:
        return {"sql": None, "explanation": None, "results": None, "summary": None,
                "error": f"Failed to generate SQL: {e}"}

    if not sql.strip().upper().startswith("SELECT"):
        return {"sql": sql, "explanation": explanation, "results": None, "summary": None,
                "error": "Only SELECT queries are allowed for safety."}

    try:
        import pandas as pd
        conn = get_connection()
        df = pd.read_sql_query(sql, conn)
        conn.close()
    except Exception as e:
        return {"sql": sql, "explanation": explanation, "results": None, "summary": None,
                "error": f"SQL execution error: {e}"}

    results_str = df.to_string(index=False, max_rows=30)
    try:
        summary_resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": SUMMARY_PROMPT.format(
                question=question, results=results_str)}],
            temperature=0.3,
            max_tokens=300,
        )
        summary = summary_resp.choices[0].message.content.strip()
    except Exception:
        summary = "Results returned successfully (summary generation failed)."

    return {
        "sql": sql,
        "explanation": explanation,
        "results": df,
        "summary": summary,
        "error": None,
    }
