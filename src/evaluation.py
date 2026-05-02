"""
Evaluation framework for the RAG system.

This module provides:
- Test dataset with ground truth
- Accuracy metrics
- Hallucination detection
- Latency measurement
- Model comparison (Mistral vs other models)
"""

from __future__ import annotations

import time
import json
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
from dataclasses import dataclass, asdict

from langchain_ollama import ChatOllama

try:
    from .config import DATA_DIR
    from .nl2sql import answer_question_nl2sql
    from .semantic_qa import answer_question_semantic
    from .agent_qa import answer_with_router
    from .db import initialize_database, run_query
except ImportError:
    from config import DATA_DIR
    from nl2sql import answer_question_nl2sql
    from semantic_qa import answer_question_semantic
    from agent_qa import answer_with_router
    from db import initialize_database, run_query


@dataclass
class TestCase:
    """A single test case with question and expected characteristics."""
    question: str
    query_type: str  # "structured", "semantic", or "hybrid"
    expected_contains: Optional[List[str]] = None  # Keywords that should appear
    expected_not_contains: Optional[List[str]] = None  # Keywords that should NOT appear
    ground_truth_query: Optional[str] = None  # SQL query for verification
    difficulty: str = "medium"  # "easy", "medium", "hard"
    category: str = "general"  # "products", "customers", "sales", etc.


@dataclass
class EvaluationResult:
    """Results from evaluating a single question."""
    question: str
    answer: str
    method: str
    latency_seconds: float
    correctness_score: float  # 0.0 to 1.0
    contains_expected: bool
    avoids_hallucination: bool
    error: Optional[str] = None


# Test Dataset
TEST_DATASET = [
    # STRUCTURED QUERIES
    TestCase(
        question="How many products are in the database?",
        query_type="structured",
        ground_truth_query="SELECT COUNT(*) FROM products",
        difficulty="easy",
        category="products",
    ),
    TestCase(
        question="List the top 5 most expensive products",
        query_type="structured",
        expected_contains=["product", "price"],
        difficulty="easy",
        category="products",
    ),
    TestCase(
        question="Which customers have placed more than 5 orders?",
        query_type="structured",
        expected_contains=["customer"],
        difficulty="medium",
        category="customers",
    ),
    TestCase(
        question="What is the total revenue from all sales?",
        query_type="structured",
        ground_truth_query="SELECT SUM(sale_amount) FROM sales",
        difficulty="easy",
        category="sales",
    ),
    TestCase(
        question="Show me products that expire in 2024",
        query_type="structured",
        expected_contains=["product", "2024"],
        difficulty="medium",
        category="products",
    ),
    
    # SEMANTIC QUERIES
    TestCase(
        question="Which products are the most profitable?",
        query_type="semantic",
        expected_contains=["profit", "product"],
        difficulty="medium",
        category="products",
    ),
    TestCase(
        question="Describe the purchasing patterns of high-value customers",
        query_type="semantic",
        expected_contains=["customer"],
        difficulty="hard",
        category="customers",
    ),
    TestCase(
        question="Which suppliers appear to be most reliable based on the data?",
        query_type="semantic",
        expected_contains=["supplier"],
        difficulty="hard",
        category="suppliers",
    ),
    TestCase(
        question="What insights can you provide about inventory management?",
        query_type="semantic",
        expected_contains=["inventory"],
        difficulty="hard",
        category="inventory",
    ),
    
    # HYBRID QUERIES
    TestCase(
        question="Show the top 5 products by sales and explain why they're successful",
        query_type="hybrid",
        expected_contains=["product", "sales"],
        difficulty="hard",
        category="sales",
    ),
    
    # EDGE CASES
    TestCase(
        question="What products does supplier 999999 provide?",
        query_type="structured",
        expected_contains=["no", "not found", "none"],  # Should handle non-existent IDs
        difficulty="medium",
        category="edge_case",
    ),
]


def evaluate_single_question(
    test_case: TestCase,
    answer_func: Callable[[str], str],
    method_name: str,
) -> EvaluationResult:
    """
    Evaluate a single test case.
    
    Args:
        test_case: TestCase to evaluate
        answer_func: Function that takes a question and returns an answer
        method_name: Name of the method being evaluated
    
    Returns:
        EvaluationResult with metrics
    """
    start_time = time.time()
    
    try:
        answer = answer_func(test_case.question)
        error = None
    except Exception as e:
        answer = ""
        error = str(e)
    
    latency = time.time() - start_time
    
    # Check if expected keywords are present
    contains_expected = True
    if test_case.expected_contains:
        answer_lower = answer.lower()
        contains_expected = any(kw.lower() in answer_lower for kw in test_case.expected_contains)
    
    # Check for hallucination (unexpected keywords)
    avoids_hallucination = True
    if test_case.expected_not_contains:
        answer_lower = answer.lower()
        avoids_hallucination = not any(kw.lower() in answer_lower for kw in test_case.expected_not_contains)
    
    # Calculate correctness score (simple heuristic)
    correctness_score = 0.0
    if error is None:
        correctness_score = 0.5  # Base score for no error
        if contains_expected:
            correctness_score += 0.3
        if avoids_hallucination:
            correctness_score += 0.2
    
    return EvaluationResult(
        question=test_case.question,
        answer=answer,
        method=method_name,
        latency_seconds=latency,
        correctness_score=correctness_score,
        contains_expected=contains_expected,
        avoids_hallucination=avoids_hallucination,
        error=error,
    )


def evaluate_method(
    method_name: str,
    answer_func: Callable[[str], str],
    test_cases: Optional[List[TestCase]] = None,
) -> List[EvaluationResult]:
    """
    Evaluate a method on all test cases.
    
    Args:
        method_name: Name of the method
        answer_func: Function to test
        test_cases: List of test cases (uses TEST_DATASET if None)
    
    Returns:
        List of EvaluationResults
    """
    if test_cases is None:
        test_cases = TEST_DATASET
    
    results = []
    
    print(f"\nEvaluating: {method_name}")
    print("=" * 70)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"[{i}/{len(test_cases)}] {test_case.question[:60]}...")
        
        result = evaluate_single_question(test_case, answer_func, method_name)
        results.append(result)
        
        print(f"  Latency: {result.latency_seconds:.2f}s | Score: {result.correctness_score:.2f}")
    
    return results


def compute_aggregate_metrics(results: List[EvaluationResult]) -> Dict[str, Any]:
    """
    Compute aggregate metrics from evaluation results.
    
    Args:
        results: List of EvaluationResults
    
    Returns:
        Dict with aggregate metrics
    """
    if not results:
        return {}
    
    total = len(results)
    successful = [r for r in results if r.error is None]
    
    metrics = {
        "total_questions": total,
        "successful_answers": len(successful),
        "failed_answers": total - len(successful),
        "success_rate": len(successful) / total if total > 0 else 0,
        "avg_correctness_score": sum(r.correctness_score for r in results) / total,
        "avg_latency_seconds": sum(r.latency_seconds for r in results) / total,
        "min_latency_seconds": min(r.latency_seconds for r in results),
        "max_latency_seconds": max(r.latency_seconds for r in results),
        "contains_expected_rate": sum(1 for r in results if r.contains_expected) / total,
        "hallucination_free_rate": sum(1 for r in results if r.avoids_hallucination) / total,
    }
    
    return metrics


def compare_models(
    models: List[str] = ["mistral", "llama3.2"],
    method: str = "agent",
) -> Dict[str, Any]:
    """
    Compare different LLM models on the same test dataset.
    
    Args:
        models: List of Ollama model names to compare
        method: Which method to use ("nl2sql", "rag", or "agent")
    
    Returns:
        Comparison results
    """
    initialize_database(force_recreate=False)
    
    comparison = {
        "method": method,
        "models": {},
    }
    
    for model in models:
        print(f"\n{'=' * 70}")
        print(f"Testing Model: {model}")
        print('=' * 70)
        
        # Create answer function based on method
        if method == "nl2sql":
            answer_func = lambda q, m=model: answer_question_nl2sql(q, model=m)
        elif method == "rag":
            answer_func = lambda q, m=model: answer_question_semantic(q, model=m, k=5)
        else:  # agent
            answer_func = lambda q, m=model: answer_with_router(q, model=m, verbose=False)["answer"]
        
        # Evaluate
        results = evaluate_method(f"{model} ({method})", answer_func)
        metrics = compute_aggregate_metrics(results)
        
        comparison["models"][model] = {
            "metrics": metrics,
            "results": results,
        }
    
    return comparison


def print_comparison_report(comparison: Dict[str, Any]) -> None:
    """Print a formatted comparison report."""
    print("\n" + "=" * 70)
    print("MODEL COMPARISON REPORT")
    print("=" * 70)
    print(f"Method: {comparison['method']}")
    print()
    
    # Create comparison table
    models = list(comparison["models"].keys())
    
    print(f"{'Metric':<30} " + " ".join([f"{m:>15}" for m in models]))
    print("-" * 70)
    
    metrics_to_show = [
        ("Success Rate", "success_rate", ".1%"),
        ("Avg Correctness", "avg_correctness_score", ".3f"),
        ("Avg Latency (s)", "avg_latency_seconds", ".2f"),
        ("Contains Expected", "contains_expected_rate", ".1%"),
        ("Hallucination Free", "hallucination_free_rate", ".1%"),
    ]
    
    for label, key, fmt in metrics_to_show:
        values = [comparison["models"][m]["metrics"][key] for m in models]
        formatted_values = []
        for v in values:
            if "%" in fmt:
                formatted_values.append(f"{v*100:{fmt[:-1]}}{fmt[-1]}")
            else:
                formatted_values.append(f"{v:{fmt}}")
        
        print(f"{label:<30} " + " ".join([f"{v:>15}" for v in formatted_values]))


def save_evaluation_results(results: List[EvaluationResult], filename: str) -> None:
    """Save evaluation results to JSON file."""
    output_path = DATA_DIR / filename
    
    results_dict = [asdict(r) for r in results]
    
    with open(output_path, 'w') as f:
        json.dump(results_dict, f, indent=2)
    
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    import sys
    
    initialize_database(force_recreate=False)
    
    print("Supply Chain RAG Evaluation Framework")
    print("=" * 70)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--compare":
        # Model comparison mode
        print("\nRunning model comparison...")
        comparison = compare_models(models=["mistral"], method="agent")
        print_comparison_report(comparison)
    
    elif len(sys.argv) > 1 and sys.argv[1] == "--full":
        # Full evaluation of all methods
        print("\nRunning full evaluation (NL2SQL, RAG, Agent)...\n")
        
        methods = {
            "NL2SQL": lambda q: answer_question_nl2sql(q),
            "RAG": lambda q: answer_question_semantic(q, k=5),
            "Agent": lambda q: answer_with_router(q, verbose=False)["answer"],
        }
        
        all_results = {}
        
        for method_name, answer_func in methods.items():
            results = evaluate_method(method_name, answer_func)
            metrics = compute_aggregate_metrics(results)
            all_results[method_name] = metrics
            
            print(f"\n{method_name} Metrics:")
            for key, value in metrics.items():
                print(f"  {key}: {value}")
            print()
        
    else:
        # Quick demo
        print("\nRunning quick evaluation on Agent method...")
        print("Use --compare for model comparison or --full for complete evaluation\n")
        
        answer_func = lambda q: answer_with_router(q, verbose=False)["answer"]
        results = evaluate_method("Agent (Router)", answer_func, TEST_DATASET[:5])
        metrics = compute_aggregate_metrics(results)
        
        print("\n" + "=" * 70)
        print("SUMMARY METRICS")
        print("=" * 70)
        for key, value in metrics.items():
            print(f"{key}: {value}")
        
        save_evaluation_results(results, "evaluation_results.json")
