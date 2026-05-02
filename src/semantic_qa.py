"""
Semantic QA using RAG (Retrieval-Augmented Generation).

Uses ChromaDB vector store + Ollama LLM to answer questions
based on retrieved supply chain context.
"""

from __future__ import annotations

from typing import Optional
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

try:
    from .vectorstore import get_retriever
except ImportError:
    from vectorstore import get_retriever


SUPPLY_CHAIN_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template="""You are a supply chain analyst assistant. Use the following context 
retrieved from the supply chain database to answer the question accurately.

Context:
{context}

Question: {question}

Instructions:
- Answer based on the context provided
- Be specific and cite numbers/names when available
- If the context doesn't contain enough information, say so clearly
- Keep the answer concise and professional

Answer:"""
)


def format_docs(docs) -> str:
    """Format retrieved documents into a single string."""
    return "\n\n".join(doc.page_content for doc in docs)


def answer_question_semantic(
    question: str,
    model: str = "mistral",
    k: int = 5,
    return_sources: bool = False,
):
    """
    Answer a question using RAG (semantic search + LLM).

    Args:
        question: The question to answer
        model: Ollama model name
        k: Number of documents to retrieve
        return_sources: If True, return (answer, sources) tuple

    Returns:
        Answer string, or (answer, sources) if return_sources=True
    """
    llm = OllamaLLM(model=model, temperature=0.0)
    retriever = get_retriever(k=k)

    # Build RAG chain using LCEL (LangChain Expression Language)
    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | SUPPLY_CHAIN_PROMPT
        | llm
        | StrOutputParser()
    )

    answer = rag_chain.invoke(question)

    if return_sources:
        docs = retriever.invoke(question)
        return answer, docs

    return answer


def answer_with_context_display(
    question: str,
    model: str = "mistral",
    k: int = 5,
):
    """Answer a question and display the retrieved sources."""
    answer, sources = answer_question_semantic(
        question, model=model, k=k, return_sources=True
    )

    print("\n" + "=" * 70)
    print("RETRIEVED CONTEXT:")
    print("=" * 70)
    for i, doc in enumerate(sources, 1):
        print(f"\n[Source {i}]")
        print(doc.page_content[:300])
        print(f"Metadata: {doc.metadata}")

    print("\n" + "=" * 70)
    print("ANSWER:")
    print("=" * 70)
    print(answer)
    print("=" * 70 + "\n")

    return answer


if __name__ == "__main__":
    print("Supply Chain Semantic QA (RAG via ChromaDB + mistral/Ollama)")
    print("Make sure you've indexed first: py -m src.vectorstore --index")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            question = input("Your question > ").strip()
            if question.lower() in ("exit", "quit", ""):
                break
            answer_with_context_display(question)
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")