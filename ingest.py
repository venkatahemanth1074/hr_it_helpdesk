import glob
import os
import re

import psycopg
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# Gemini's OpenAI-compatible endpoint, same as agent.py
client = OpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    api_key=os.environ["GEMINI_API_KEY"],
)

EMBED_MODEL = "gemini-embedding-001"
DIM = 768  # must match vector(768) in the table below


def split_into_chunks(path):
    """Split a markdown file into one chunk per '## ' section."""
    text = open(path, encoding="utf-8").read()
    sections = re.split(r"\n(?=## )", text)
    chunks = []
    for section in sections:
        section = section.strip()
        if section.startswith("## "):
            heading = section.splitlines()[0][3:].strip()
            chunks.append((heading, section))
    return chunks


def embed(texts):
    """Send texts to Gemini and return one list of 768 numbers per text."""
    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=texts,
        dimensions=DIM,
    )
    return [item.embedding for item in response.data]


def main():
    docs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
    files = sorted(glob.glob(os.path.join(docs_dir, "*.md")))

    rows = []  # (source, heading, content)
    for path in files:
        name = os.path.basename(path)
        for heading, content in split_into_chunks(path):
            rows.append((name, heading, content))
    print(f"Found {len(files)} files and {len(rows)} chunks")

    vectors = embed([content for _, _, content in rows])

    conn = psycopg.connect(
        host="localhost",
        port=5432,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS policy_chunks (
                id        SERIAL PRIMARY KEY,
                source    TEXT NOT NULL,
                heading   TEXT NOT NULL,
                content   TEXT NOT NULL,
                embedding vector(768) NOT NULL
            )
            """
        )
        cur.execute("TRUNCATE policy_chunks")  # clear old rows so reruns don't duplicate
        for (source, heading, content), vec in zip(rows, vectors):
            # pgvector accepts a text form like "[0.1,0.2,...]"
            vec_text = "[" + ",".join(str(x) for x in vec) + "]"
            cur.execute(
                "INSERT INTO policy_chunks (source, heading, content, embedding) "
                "VALUES (%s, %s, %s, %s::vector)",
                (source, heading, content, vec_text),
            )
    conn.commit()
    conn.close()
    print(f"Stored {len(rows)} chunks in policy_chunks")


if __name__ == "__main__":
    main()