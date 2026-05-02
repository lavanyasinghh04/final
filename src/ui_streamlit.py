"""Streamlit UI for the Supply Chain RAG System."""

from __future__ import annotations

import textwrap

import streamlit as st

from simple_qa import answer_question
from semantic_qa import answer_question_semantic
from agent_qa import answer_with_router


def main() -> None:
    st.set_page_config(
        page_title="Supply Chain RAG System",
        page_icon="📦",
        layout="centered",
    )

    st.title("📦 Supply Chain RAG System")
    st.caption(
        "Ask questions in natural language. The system intelligently routes between "
        "SQL queries and semantic search for the best answers."
    )

    # Sidebar for settings
    st.sidebar.title("⚙️ Settings")
    
    query_method = st.sidebar.selectbox(
        "Query Method",
        options=["Auto (Intelligent Agent)", "NL2SQL Only", "RAG Only"],
        index=0,
        help="Choose how to answer questions"
    )
    
    if query_method in ["Auto (Intelligent Agent)", "RAG Only"]:
        k_docs = st.sidebar.slider(
            "Documents to Retrieve (k)",
            min_value=1,
            max_value=10,
            value=5,
            help="Number of relevant documents for RAG"
        )
    else:
        k_docs = 5
    
    show_sources = st.sidebar.checkbox(
        "Show Retrieved Sources",
        value=False,
        help="Display source documents used for RAG answers"
    )

    with st.sidebar.expander("ℹ️ How this works", expanded=False):
        st.write(
            textwrap.dedent(
                """
                **Three Query Methods:**
                
                1. **Auto (Agent)**: Intelligently routes between SQL and RAG
                   - Structured queries → NL2SQL
                   - Semantic queries → RAG
                   - Complex queries → Both
                
                2. **NL2SQL Only**: Direct database queries
                   - Best for: counts, lists, precise values
                   - Uses: Schema → LLM → SQL → Results
                
                3. **RAG Only**: Semantic search
                   - Best for: trends, recommendations, analysis
                   - Uses: ChromaDB → Retrieval → LLM → Answer
                
                **Requirements:**
                - Ollama running locally
                - Models: `mistral`, `nomic-embed-text`
                - Database indexed (run: `python -m src.vectorstore --index`)
                """
            )
        )

    with st.sidebar.expander("🔧 Setup Instructions", expanded=False):
        st.code(
            """# 1. Install dependencies
pip install -r requirements.txt

# 2. Pull Ollama models
ollama pull mistral
ollama pull nomic-embed-text

# 3. Index the database (one-time)
python -m src.vectorstore --index

# 4. Run the UI
streamlit run src/ui_streamlit.py""",
            language="bash"
        )

    # Main query interface
    st.markdown("### 💬 Ask a Question")
    
    example_questions = {
        "Structured": [
            "How many products are there?",
            "List the top 5 products by selling price",
            "Which customers have placed more than 3 orders?",
        ],
        "Semantic": [
            "Which products are most profitable?",
            "Which suppliers appear to be most reliable?",
            "What insights can you provide about inventory management?",
        ],
        "Hybrid": [
            "Show top selling products and explain why they're successful",
            "Which customers generate the most revenue and what do they buy?",
        ]
    }
    
    # Example questions in expandable section
    with st.expander("📝 Example Questions", expanded=False):
        for category, questions in example_questions.items():
            st.markdown(f"**{category}:**")
            for q in questions:
                if st.button(q, key=q):
                    st.session_state.question = q
            st.markdown("")
    
    question = st.text_area(
        "Your question about the supply chain:",
        height=100,
        value=st.session_state.get("question", ""),
        placeholder="e.g., Which products have high profit margins?",
    )

    col1, col2 = st.columns([1, 3])
    with col1:
        run_clicked = st.button("🔍 Ask", type="primary")
    with col2:
        clear_clicked = st.button("🗑️ Clear")

    if clear_clicked:
        st.session_state.question = ""
        st.rerun()

    if run_clicked and question.strip():
        with st.spinner("🤔 Thinking..."):
            try:
                # Route based on selected method
                if query_method == "NL2SQL Only":
                    answer = answer_question(question.strip())
                    method_used = "NL2SQL"
                    sources = None
                    
                elif query_method == "RAG Only":
                    if show_sources:
                        result = answer_question_semantic(
                            question.strip(),
                            k=k_docs,
                            return_sources=True
                        )
                        answer = result["answer"]
                        sources = result.get("source_documents", [])
                    else:
                        answer = answer_question_semantic(
                            question.strip(),
                            k=k_docs,
                            return_sources=False
                        )
                        sources = None
                    method_used = "RAG"
                    
                else:  # Auto (Intelligent Agent)
                    result = answer_with_router(
                        question.strip(),
                        k=k_docs,
                        verbose=False
                    )
                    answer = result["answer"]
                    method_used = result["method"].upper()
                    sources = result.get("sources", None) if show_sources else None
                
            except Exception as e:
                st.error(f"❌ Error: {e}")
                return

        # Display results
        st.markdown("### 💡 Answer")
        
        # Show method badge
        method_colors = {
            "NL2SQL": "blue",
            "RAG": "green",
            "HYBRID": "orange",
            "nl2sql": "blue",
            "rag": "green",
            "hybrid": "orange",
        }
        color = method_colors.get(method_used, "gray")
        st.markdown(f"<span style='background-color: {color}; color: white; padding: 4px 8px; border-radius: 4px; font-size: 0.8em;'>Method: {method_used}</span>", unsafe_allow_html=True)
        st.markdown("")
        
        # Show answer
        st.write(answer)
        
        # Show sources if available
        if sources and len(sources) > 0:
            st.markdown("---")
            st.markdown(f"### 📚 Retrieved Sources ({len(sources)} documents)")
            
            for i, doc in enumerate(sources, 1):
                with st.expander(f"Source {i}", expanded=(i == 1)):
                    st.write(doc.page_content)
                    
                    # Show metadata
                    if doc.metadata:
                        st.markdown("**Metadata:**")
                        metadata_items = {k: v for k, v in doc.metadata.items() 
                                        if k not in ["source"] and len(str(v)) < 100}
                        st.json(metadata_items)


if __name__ == "__main__":
    main()

