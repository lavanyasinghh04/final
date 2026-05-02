"""Small demo for turning DB rows into text documents."""

from __future__ import annotations

from typing import List

from .db import get_sample_rows, initialize_database
from .text_utils import product_row_to_text


def build_product_text_corpus(limit: int = 20) -> List[str]:
    """Fetch product rows and convert them into text snippets."""
    rows = get_sample_rows(limit=limit)
    docs = [product_row_to_text(row) for row in rows]
    return docs


def main() -> None:
    initialize_database(force_recreate=False)

    docs = build_product_text_corpus(limit=10)

    print("Product text documents (ready for embedding):\n")
    for i, doc in enumerate(docs, start=1):
        print(f"[DOC {i}] {doc}")


if __name__ == "__main__":
    main()

