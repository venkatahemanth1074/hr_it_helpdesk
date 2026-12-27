import os
import re
import sys

import psycopg
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from openai import OpenAI

from guardrails import clean_chunk

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
embed_client = OpenAI(base_url=GEMINI_URL, api_key=os.environ["GEMINI_API_KEY"])

mcp = FastMCP("hr-it-helpdesk")


def connect():
    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def normalize_id(raw):
    """Accept '102', 'e102', 'E 102' and return 'E102'. Anything else is returned unchanged."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw).upper()
    match = re.fullmatch(r"E?(\d{3})", cleaned)
    if match:
        return f"E{match.group(1)}"
    return cleaned


@mcp.tool()
def get_leave_balance(employee_id: str) -> str:
    """Return how many leave days an employee has left. Input is an employee ID such as E102.
    Digits alone (such as 102) are accepted and treated as E102."""
    emp_id = normalize_id(employee_id)
    conn = connect()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT full_name, leave_days_total - leave_days_used "
            "FROM employees WHERE employee_id = %s",
            (emp_id,),
        )
        row = cur.fetchone()
    conn.close()

    if row is None:
        return f"No employee found with ID {emp_id}."
    return f"{row[0]} has {row[1]} leave days left."


@mcp.tool()
def search_policies(question: str) -> str:
    """Search the HR and IT policy documents. Use this for any policy question.
    Returns the most relevant sections, each labelled with its source file name."""
    response = embed_client.embeddings.create(
        model="gemini-embedding-001",
        input=[question],
        dimensions=768,
    )
    vec_text = "[" + ",".join(str(x) for x in response.data[0].embedding) + "]"

    conn = connect()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT source, heading, content FROM policy_chunks "
            "ORDER BY embedding <=> %s::vector LIMIT 3",
            (vec_text,),
        )
        rows = cur.fetchall()
    conn.close()

    parts = []
    for source, heading, content in rows:
        clean, removed = clean_chunk(content)
        if removed:
            # stderr, not stdout: stdout carries the MCP protocol
            print(f"[guardrail] removed {removed} line(s) from {source}", file=sys.stderr)
        parts.append(f"[Source: {source}, section: {heading}]\n{clean}")
    return "\n\n".join(parts)


if __name__ == "__main__":
    mcp.run()