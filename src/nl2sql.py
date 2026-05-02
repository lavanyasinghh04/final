"""
NL2SQL: convert a natural language question into a SQL query, run it, and
return the results.
"""

from __future__ import annotations

import re
from typing import List, Optional

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

try:
    # When used as part of the `src` package (e.g. `python -m src.simple_qa`)
    from .db import get_schema_description, initialize_database, run_query
except ImportError:
    # When modules are imported directly from the `src` folder (e.g. via Streamlit)
    from db import get_schema_description, initialize_database, run_query


def _extract_sql_from_response(text: str) -> Optional[str]:
    """Extract a `SELECT ...` query from the model output."""
    block_match = re.search(r"```(?:sql)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if block_match:
        return block_match.group(1).strip()
    select_match = re.search(r"(SELECT\s[\s\S]*?)(?:;|\n\n|$)", text, re.IGNORECASE | re.DOTALL)
    if select_match:
        return select_match.group(1).strip()
    return None


def _validate_select_only(sql: str) -> bool:
    """Only allow read-only `SELECT` queries."""
    stripped = sql.strip().upper()
    if not stripped.startswith("SELECT"):
        return False
    dangerous = ["DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE", "TRUNCATE"]
    for kw in dangerous:
        if re.search(rf"\b{kw}\b", stripped):
            return False
    return True


def generate_sql(question: str, schema: str, model: str = "mistral") -> Optional[str]:
    """Generate a SQLite `SELECT` query using the LLM + schema."""
    system = SystemMessage(
        content=(
            "You are a SQL expert for a SQLite supply chain database. "
            "Given a natural language question and the database schema, "
            "generate a single SQLite-compatible SELECT query that answers the question. "
            "Use only the tables and columns described in the schema. "
            "Return ONLY the SQL query, no explanation. Use SQLite syntax "
            "(e.g., use || for string concatenation, no LIMIT 0, 5)."
        )
    )
    human = HumanMessage(
        content=f"{schema}\n\nQuestion: {question}\n\nSQL query:"
    )

    llm = ChatOllama(model=model)
    response = llm.invoke([system, human])
    raw = response.content or ""

    sql = _extract_sql_from_response(raw)
    if sql and _validate_select_only(sql):
        return sql
    return None


def format_results_as_text(rows: List[dict], max_rows: int = 20) -> str:
    """Format rows for display."""
    if not rows:
        return "No rows returned."
    if len(rows) > max_rows:
        truncated = rows[:max_rows]
        suffix = f"\n... and {len(rows) - max_rows} more rows."
    else:
        truncated = rows
        suffix = ""

    lines = []
    for i, row in enumerate(truncated, start=1):
        parts = [f"{k}={v}" for k, v in row.items()]
        lines.append(f"  {i}. " + ", ".join(parts))
    return "\n".join(lines) + suffix


def answer_question_nl2sql(
    question: str,
    model: str = "mistral",
    max_results: int = 20,
) -> str:
    """End-to-end flow: NL question -> SQL -> execute -> formatted output."""
    initialize_database(force_recreate=False)
    schema = get_schema_description()

    sql = generate_sql(question, schema, model=model)
    if not sql:
        return (
            "I couldn't generate a valid SQL query for that question. "
            "Try asking about data in the supply chain (e.g., products, orders, "
            "suppliers, inventory, prices, quantities)."
        )

    try:
        rows = run_query(sql)
        result_text = format_results_as_text(rows, max_rows=max_results)
        if not rows:
            return f"No matching data found for: \"{question}\""
        return f"Query results:\n{result_text}"
    except Exception as e:
        return (
            f"The generated query failed: {e}\n\n"
            f"Generated SQL: {sql}\n\n"
            "Please try rephrasing your question."
        )
