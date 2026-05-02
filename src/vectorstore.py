"""
Vector store management using ChromaDB for the supply chain RAG system.
"""

from __future__ import annotations

from typing import List
from pathlib import Path

from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

try:
    from .config import DATA_DIR
    from .document_builder import build_all_documents
except ImportError:
    from config import DATA_DIR
    from document_builder import build_all_documents


CHROMA_DIR = DATA_DIR / "chroma_db"


def get_embedding_model(model_name: str = "nomic-embed-text") -> OllamaEmbeddings:
    return OllamaEmbeddings(model=model_name)


def initialize_vectorstore(
    collection_name: str = "supply_chain",
    embedding_model: str = "nomic-embed-text",
) -> Chroma:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    embeddings = get_embedding_model(embedding_model)
    vectorstore = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
    )
    return vectorstore


def chunk_documents(
    documents: List[Document],
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[Document]:
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = text_splitter.split_documents(documents)
    return chunks


def index_database(
    force_recreate: bool = False,
    include_enriched: bool = True,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    embedding_model: str = "nomic-embed-text",
    batch_size: int = 100,
) -> Chroma:
    """Index the entire supply chain database into ChromaDB."""
    vectorstore = initialize_vectorstore(
        collection_name="supply_chain",
        embedding_model=embedding_model,
    )

    if force_recreate:
        try:
            vectorstore.delete_collection()
            print("Deleted existing collection.")
        except Exception as e:
            print(f"Note: {e}")
        vectorstore = initialize_vectorstore(
            collection_name="supply_chain",
            embedding_model=embedding_model,
        )
    else:
        try:
            count = vectorstore._collection.count()
            if count > 0:
                print(f"Collection already has {count} documents. Use force_recreate=True to rebuild.")
                return vectorstore
        except Exception:
            pass

    print("Building documents from database...")
    documents = build_all_documents(include_enriched=include_enriched)
    print(f"Created {len(documents)} documents.")

    print("Chunking documents...")
    chunks = chunk_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    print(f"Created {len(chunks)} chunks.")

    print("Generating embeddings and indexing (this may take a few minutes)...")
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        vectorstore.add_documents(batch)
        print(f"  Indexed {min(i + batch_size, len(chunks))}/{len(chunks)} chunks")

    print(f"Successfully indexed {len(chunks)} chunks into ChromaDB!")
    return vectorstore


def search_similar(
    query: str,
    k: int = 5,
    embedding_model: str = "nomic-embed-text",
) -> List[Document]:
    vectorstore = initialize_vectorstore(embedding_model=embedding_model)
    return vectorstore.similarity_search(query, k=k)


def search_similar_with_scores(
    query: str,
    k: int = 5,
    embedding_model: str = "nomic-embed-text",
) -> List[tuple]:
    vectorstore = initialize_vectorstore(embedding_model=embedding_model)
    return vectorstore.similarity_search_with_score(query, k=k)


def get_retriever(
    k: int = 5,
    embedding_model: str = "nomic-embed-text",
    search_type: str = "similarity",
):
    vectorstore = initialize_vectorstore(embedding_model=embedding_model)
    return vectorstore.as_retriever(
        search_type=search_type,
        search_kwargs={"k": k}
    )


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--index":
        print("Indexing database...")
        index_database(force_recreate=True, include_enriched=True)
    else:
        print("Run with --index flag to index the database.")
        print("Example: python -m src.vectorstore --index")