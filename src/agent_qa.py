"""
Intelligent agent system that decides between NL2SQL and RAG approaches.

The agent analyzes the question and chooses the best strategy:
- NL2SQL: For precise, quantitative queries (counts, sums, specific values)
- RAG: For qualitative, contextual, or analytical questions
- Both: For complex questions requiring both approaches
"""

from __future__ import annotations

from typing import Dict, Any, List, Optional
from enum import Enum

from langchain_ollama import ChatOllama
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate

try:
    from .nl2sql import answer_question_nl2sql
    from .semantic_qa import answer_question_semantic
    from .db import initialize_database
except ImportError:
    from nl2sql import answer_question_nl2sql
    from semantic_qa import answer_question_semantic
    from db import initialize_database


class QueryType(Enum):
    """Types of queries the system can handle."""
    STRUCTURED = "structured"  # Best for NL2SQL
    SEMANTIC = "semantic"      # Best for RAG
    HYBRID = "hybrid"          # Needs both approaches


def classify_query(question: str, model: str = "mistral") -> QueryType:
    """
    Classify the query type to determine the best approach.
    
    Args:
        question: User's natural language question
        model: LLM model to use for classification
    
    Returns:
        QueryType indicating the best approach
    """
    classification_prompt = """Analyze this question about a supply chain database and classify it:

Question: "{question}"

Classification guidelines:
- STRUCTURED: Questions asking for specific numbers, counts, lists, precise values, aggregations
  Examples: "How many products?", "List top 5 customers", "Total sales in January"
  
- SEMANTIC: Questions requiring interpretation, trends, recommendations, comparisons, analysis
  Examples: "Which suppliers are reliable?", "Describe inventory patterns", "What products should we focus on?"
  
- HYBRID: Questions needing both precise data AND interpretation
  Examples: "Show sales trends and recommend actions", "Which products are underperforming and why?"

Respond with ONLY ONE WORD: STRUCTURED, SEMANTIC, or HYBRID"""

    llm = ChatOllama(model=model, temperature=0)
    
    prompt = classification_prompt.format(question=question)
    response = llm.invoke(prompt)
    
    classification = response.content.strip().upper()
    
    if "STRUCTURED" in classification:
        return QueryType.STRUCTURED
    elif "HYBRID" in classification:
        return QueryType.HYBRID
    else:
        return QueryType.SEMANTIC


def answer_with_router(
    question: str,
    model: str = "mistral",
    k: int = 5,
    verbose: bool = True,
) -> Dict[str, Any]:
    """
    Route the question to the appropriate answering strategy.
    
    Args:
        question: Natural language question
        model: LLM model to use
        k: Number of documents for RAG retrieval
        verbose: If True, prints routing decisions
    
    Returns:
        Dict with answer, method used, and metadata
    """
    initialize_database(force_recreate=False)
    
    # Classify the query
    query_type = classify_query(question, model=model)
    
    if verbose:
        print(f"Query classified as: {query_type.value.upper()}")
        print(f"Routing strategy: ", end="")
    
    result = {
        "question": question,
        "query_type": query_type.value,
        "answer": None,
        "method": None,
        "sources": None,
    }
    
    if query_type == QueryType.STRUCTURED:
        if verbose:
            print("Using NL2SQL (direct database query)\n")
        
        try:
            answer = answer_question_nl2sql(question, model=model)
            result["answer"] = answer
            result["method"] = "nl2sql"
        except Exception as e:
            result["answer"] = f"NL2SQL Error: {e}"
            result["method"] = "nl2sql_failed"
    
    elif query_type == QueryType.SEMANTIC:
        if verbose:
            print("Using RAG (semantic retrieval + generation)\n")
        
        try:
            rag_result = answer_question_semantic(
                question,
                model=model,
                k=k,
                return_sources=True,
            )
            result["answer"] = rag_result["answer"]
            result["method"] = "rag"
            result["sources"] = rag_result["source_documents"]
        except Exception as e:
            result["answer"] = f"RAG Error: {e}"
            result["method"] = "rag_failed"
    
    else:  # HYBRID
        if verbose:
            print("Using HYBRID (both NL2SQL and RAG)\n")
        
        # First get structured data via NL2SQL
        try:
            sql_answer = answer_question_nl2sql(question, model=model)
        except Exception as e:
            sql_answer = f"SQL query failed: {e}"
        
        # Then get semantic context via RAG
        try:
            rag_result = answer_question_semantic(
                question,
                model=model,
                k=k,
                return_sources=True,
            )
            rag_answer = rag_result["answer"]
            sources = rag_result["source_documents"]
        except Exception as e:
            rag_answer = f"RAG retrieval failed: {e}"
            sources = []
        
        # Combine both answers
        combined = f"""Based on database query:
{sql_answer}

Additional context from semantic analysis:
{rag_answer}"""
        
        result["answer"] = combined
        result["method"] = "hybrid"
        result["sources"] = sources
    
    return result


def create_agent_with_tools(model: str = "mistral") -> AgentExecutor:
    """
    Create a LangChain agent with both NL2SQL and RAG tools.
    
    Args:
        model: LLM model to use
    
    Returns:
        AgentExecutor that can decide which tool to use
    """
    # Define tools
    tools = [
        Tool(
            name="SQL_Query",
            func=lambda q: answer_question_nl2sql(q, model=model),
            description=(
                "Useful for answering precise, quantitative questions about the supply chain database. "
                "Use this for: counts, sums, averages, lists, filtering, sorting, specific values. "
                "Examples: 'How many products?', 'List customers in California', 'Total sales in Q1'."
            ),
        ),
        Tool(
            name="Semantic_Search",
            func=lambda q: answer_question_semantic(q, model=model, k=5),
            description=(
                "Useful for answering qualitative, contextual, or analytical questions. "
                "Use this for: trends, patterns, recommendations, comparisons, interpretations. "
                "Examples: 'Which suppliers are reliable?', 'Describe sales patterns', 'What should we prioritize?'."
            ),
        ),
    ]
    
    # Agent prompt
    prompt = PromptTemplate(
        input_variables=["tools", "tool_names", "input", "agent_scratchpad"],
        template="""You are an AI assistant for a supply chain database. You have access to two tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Question: {input}
{agent_scratchpad}"""
    )
    
    # Create agent
    llm = ChatOllama(model=model, temperature=0)
    agent = create_react_agent(llm, tools, prompt)
    
    # Create executor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=3,
        handle_parsing_errors=True,
    )
    
    return agent_executor


def answer_with_agent(question: str, model: str = "mistral") -> str:
    """
    Answer a question using the agent system.
    
    Args:
        question: Natural language question
        model: LLM model to use
    
    Returns:
        Answer string
    """
    initialize_database(force_recreate=False)
    
    agent_executor = create_agent_with_tools(model=model)
    
    try:
        result = agent_executor.invoke({"input": question})
        return result["output"]
    except Exception as e:
        return f"Agent error: {e}"


if __name__ == "__main__":
    import sys
    
    print("Supply Chain Intelligent Agent System")
    print("=" * 70)
    print("The agent will automatically choose between:")
    print("  - NL2SQL for structured queries")
    print("  - RAG for semantic queries")
    print("  - Both for hybrid queries")
    print("=" * 70)
    print()
    
    # Demo questions
    demo_questions = [
        "How many products cost more than $100?",  # STRUCTURED
        "Which suppliers have the best track record?",  # SEMANTIC
        "Show me top selling products and explain why they're popular",  # HYBRID
    ]
    
    if len(sys.argv) > 1:
        # Use command line argument
        question = " ".join(sys.argv[1:])
        result = answer_with_router(question, verbose=True)
        print(f"\nAnswer:\n{result['answer']}")
    else:
        # Run demo
        print("Running demo with sample questions...\n")
        for q in demo_questions:
            print(f"\nQuestion: {q}")
            result = answer_with_router(q, verbose=True)
            print(f"\nAnswer:\n{result['answer']}")
            print("\n" + "=" * 70 + "\n")
