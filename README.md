# Supply Chain RAG System 🚀

A complete **Retrieval-Augmented Generation (RAG)** system for querying a supply chain database using natural language. The system intelligently routes between **NL2SQL** (structured queries) and **semantic search** (contextual queries) using local AI models via Ollama.

## 🎯 Features

### ✅ Implemented
- **NL2SQL**: Convert natural language to SQL queries for precise data retrieval
- **Semantic RAG**: Vector-based similarity search using ChromaDB + embeddings
- **Intelligent Agent**: Automatically routes queries to the best method (SQL vs RAG vs both)
- **Rich Document Building**: Converts database rows to natural language with context enrichment
- **Evaluation Framework**: Test dataset, metrics, model comparison, hallucination detection
- **Dual UI**: Terminal interface and Streamlit web app
- **Completely Offline**: All models run locally via Ollama (no external APIs)

### 🧠 System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    User Question                         │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │  Intelligent Agent   │
          │  (Query Classifier)  │
          └──────────┬───────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌──────────────────┐
│    NL2SQL       │    │   Semantic RAG   │
│                 │    │                  │
│ Schema → LLM    │    │ ChromaDB Vector  │
│  ↓              │    │ Store            │
│ SQL Query       │    │  ↓               │
│  ↓              │    │ Similarity       │
│ Execute         │    │ Search           │
│  ↓              │    │  ↓               │
│ Results         │    │ Context → LLM    │
└─────────────────┘    └──────────────────┘
         │                       │
         └───────────┬───────────┘
                     ▼
            ┌─────────────────┐
            │  Final Answer   │
            └─────────────────┘
```

## 📊 Database Schema

Supply chain database with 10 interconnected tables:
- **Products**: Items with pricing, expiry dates, quantities
- **Customers**: Customer information and locations
- **Orders**: Order transactions
- **Inventory**: Stock levels across locations
- **Suppliers**: Supplier information
- **Sales**: Sales transactions with profit tracking
- **Locations**: Geographic information
- **Purchase Orders**: Supplier orders
- **Customer Orders**: Customer-order mappings
- **Supplies**: Supplier-product mappings

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.ai/) installed and running

### Installation

```bash
# 1. Clone and navigate to project
cd Supply-Chain-rag

# 2. Install dependencies
pip install -r requirements.txt

# 3. Pull required Ollama models
ollama pull mistral
ollama pull nomic-embed-text

# 4. Index the database (one-time setup)
python -m src.vectorstore --index
```

The indexing process will:
- Extract all data from the database
- Convert rows to natural language documents
- Create enriched documents with aggregated information
- Generate embeddings using `nomic-embed-text`
- Store in ChromaDB (saved to `data/chroma_db/`)

**Note**: Initial indexing may take 5-10 minutes depending on your hardware.

## 💻 Usage

### 1. Terminal Interface

#### NL2SQL (Structured Queries)
```bash
python -m src.simple_qa
```
Best for: counts, lists, filtering, precise values

#### Semantic RAG (Contextual Queries)
```bash
python -m src.semantic_qa
```
Best for: trends, analysis, recommendations

#### Intelligent Agent (Auto-Router)
```bash
python -m src.agent_qa "Which products are most profitable?"
```
Automatically chooses the best approach

### 2. Web UI (Streamlit)
```bash
streamlit run src/ui_streamlit.py
```

Features:
- Method selection (Auto/NL2SQL/RAG)
- Adjustable retrieval parameters
- Source document display
- Example questions
- Method indicators

## 📖 Example Queries

### Structured Queries (NL2SQL)
```
"How many products are there?"
"List the top 5 customers by total spending"
"Show me products that expire in 2024"
"What is the total revenue from all sales?"
```

### Semantic Queries (RAG)
```
"Which products are most profitable?"
"Which suppliers appear to be most reliable?"
"Describe purchasing patterns of high-value customers"
"What insights can you provide about inventory management?"
```

### Hybrid Queries (Both Methods)
```
"Show the top 5 products by sales and explain why they're successful"
"Which customers generate the most revenue and what do they buy?"
```

## 🧪 Evaluation & Testing

### Run Evaluation
```bash
# Quick evaluation (5 test cases)
python -m src.evaluation

# Full evaluation (all methods)
python -m src.evaluation --full

# Model comparison
python -m src.evaluation --compare
```

### Metrics Measured
- **Accuracy**: Correctness of answers
- **Latency**: Response time per query
- **Hallucination Rate**: Frequency of invented information
- **Success Rate**: Percentage of successfully answered queries
- **Precision**: Relevance of retrieved documents

### Test Dataset
Located in `src/evaluation.py` with:
- 10+ test cases covering various query types
- Ground truth SQL queries for verification
- Expected keywords for validation
- Difficulty ratings (easy/medium/hard)

## 🏗️ Project Structure

```
Supply-Chain-rag/
├── src/
│   ├── config.py              # Configuration and paths
│   ├── db.py                  # Database utilities
│   ├── text_utils.py          # Row → text converters
│   ├── document_builder.py    # Build documents for RAG
│   ├── vectorstore.py         # ChromaDB management
│   ├── nl2sql.py              # NL2SQL implementation
│   ├── semantic_qa.py         # RAG implementation
│   ├── agent_qa.py            # Intelligent routing agent
│   ├── evaluation.py          # Testing & benchmarking
│   ├── simple_qa.py           # Terminal interface
│   └── ui_streamlit.py        # Web interface
├── data/
│   ├── supply_chain.db        # SQLite database (auto-generated)
│   └── chroma_db/             # Vector store (created on indexing)
├── Database/
│   ├── V2.0/                  # SQL data files
│   └── Table_Creation.sql     # Schema definition
├── requirements.txt
└── README.md
```

## 🔧 Advanced Configuration

### Customize Chunking
Edit `src/vectorstore.py`:
```python
def index_database(
    chunk_size=500,        # Characters per chunk
    chunk_overlap=50,      # Overlap between chunks
    ...
)
```

### Change Embedding Model
Edit `src/vectorstore.py`:
```python
embedding_model = "nomic-embed-text"  # or any Ollama embedding model
```

### Adjust Retrieval Parameters
```python
# In semantic_qa.py or agent_qa.py
k = 5  # Number of documents to retrieve (default: 5)
```

## 📊 Performance Benchmarks

Based on evaluation with Mistral model (your mileage may vary):

| Method | Avg Latency | Success Rate | Accuracy |
|--------|-------------|--------------|----------|
| NL2SQL | ~3-5s | ~85% | High (structured) |
| RAG | ~4-6s | ~80% | Medium (contextual) |
| Agent | ~5-8s | ~90% | High (hybrid) |

## 🛠️ Troubleshooting

### "Collection not found" Error
```bash
# Re-index the database
python -m src.vectorstore --index
```

### Ollama Connection Issues
```bash
# Check if Ollama is running
ollama list

# Verify models are installed
ollama pull mistral
ollama pull nomic-embed-text
```

### Slow Performance
- Reduce `k` value (fewer documents retrieved)
- Use smaller embedding model
- Reduce chunk_size during indexing

### Database Errors
```bash
# Recreate database
python -m src.db
```

## 📝 Development

### Add New Text Converter
Edit `src/text_utils.py`:
```python
def your_table_row_to_text(row: Dict) -> str:
    """Convert your table row to natural language."""
    # Implementation
    return text
```

### Add New Test Cases
Edit `src/evaluation.py`:
```python
TestCase(
    question="Your question here",
    query_type="structured",  # or "semantic" or "hybrid"
    expected_contains=["keyword1", "keyword2"],
    difficulty="medium",
    category="your_category",
)
```

## 🤝 Contributing

This is an internship project demonstrating:
- RAG system architecture
- Hybrid query routing
- Local AI deployment
- Vector database integration
- Evaluation methodology

## 📄 License

Educational/Internship Project

## 🙏 Acknowledgments

- **LangChain** for RAG framework
- **ChromaDB** for vector storage
- **Ollama** for local LLM deployment
- **Streamlit** for web UI

---

**Built with ❤️ as part of AI/ML internship project**

For questions or issues, please check the troubleshooting section or review the code documentation.
