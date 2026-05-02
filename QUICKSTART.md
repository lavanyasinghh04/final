# Quick Start Guide 🚀

Get up and running with the Supply Chain RAG system in 5 minutes!

## Prerequisites Check ✅

Before starting, make sure you have:
- [ ] Python 3.10 or higher installed
- [ ] Ollama installed ([download here](https://ollama.ai/))
- [ ] At least 8GB RAM available
- [ ] ~5GB free disk space

## Step-by-Step Setup

### 1. Install Dependencies (2 minutes)

```bash
cd Supply-Chain-rag
pip install -r requirements.txt
```

Expected output: All packages installed successfully

### 2. Download AI Models (3-5 minutes)

```bash
# Download the LLM model (Mistral, ~4.1GB)
ollama pull mistral

# Download the embedding model (~274MB)
ollama pull nomic-embed-text
```

**Wait for both downloads to complete before proceeding!**

### 3. Initialize Database (Automatic)

The database will be created automatically on first run. No action needed!

### 4. Index the Database (5-10 minutes, one-time only)

```bash
python -m src.vectorstore --index
```

This will:
- ✓ Extract data from database
- ✓ Convert to natural language
- ✓ Generate embeddings
- ✓ Store in ChromaDB

**Expected output:**
```
Building documents from database...
Created 500+ documents.
Chunking documents...
Created 1000+ chunks.
Generating embeddings and indexing...
  Indexed 100/1000 chunks
  Indexed 200/1000 chunks
  ...
✓ Successfully indexed 1000+ chunks into ChromaDB!
```

**⚠️ This only needs to be done ONCE. The vector database is saved to disk.**

### 5. Test the System

#### Option A: Terminal Interface
```bash
python -m src.agent_qa "How many products are there?"
```

Expected: Answer with method used (NL2SQL/RAG)

#### Option B: Web Interface
```bash
streamlit run src/ui_streamlit.py
```

Expected: Browser opens with UI at http://localhost:8501

## First Queries to Try 🎯

### Start with Simple Structured Queries:
1. "How many products are there?"
2. "List the top 5 products by price"
3. "What is the total revenue?"

### Try Semantic Queries:
1. "Which products are most profitable?"
2. "Which suppliers are most reliable?"
3. "What insights can you provide about sales?"

### Try Hybrid Queries:
1. "Show top products and explain why they're successful"
2. "Which customers buy the most and what do they purchase?"

## Verification Checklist ✓

After setup, verify everything works:

- [ ] `ollama list` shows both `mistral` and `nomic-embed-text`
- [ ] `data/supply_chain.db` file exists
- [ ] `data/chroma_db/` directory exists with content
- [ ] Test query returns a proper answer
- [ ] Web UI loads without errors

## Common Issues & Fixes 🔧

### Issue 1: "Collection not found"
**Solution:** You need to index first!
```bash
python -m src.vectorstore --index
```

### Issue 2: "Connection refused" (Ollama)
**Solution:** Start Ollama service
```bash
# On macOS/Linux
ollama serve

# Check it's running
ollama list
```

### Issue 3: Slow responses
**Solution:** This is normal for first query (model loading). Subsequent queries are faster.

### Issue 4: "ModuleNotFoundError"
**Solution:** Install dependencies again
```bash
pip install -r requirements.txt --upgrade
```

## What's Next? 📚

1. **Explore Different Methods:**
   - Try `python -m src.simple_qa` for NL2SQL only
   - Try `python -m src.semantic_qa` for RAG only
   - Try `python -m src.agent_qa` for intelligent routing

2. **Run Evaluations:**
   ```bash
   python -m src.evaluation
   ```

3. **Compare Methods:**
   ```bash
   python -m src.evaluation --full
   ```

4. **Read Full Documentation:**
   - See `README.md` for complete details
   - Check `project_analysis.md` for architecture

## System Requirements

**Minimum:**
- CPU: 4 cores
- RAM: 8GB
- Storage: 10GB free
- OS: Windows 10+, macOS 10.15+, Linux (Ubuntu 20.04+)

**Recommended:**
- CPU: 8 cores
- RAM: 16GB
- Storage: 20GB free
- GPU: Optional (for faster inference)

## Getting Help

If you encounter issues:
1. Check the Troubleshooting section in README.md
2. Verify all prerequisites are met
3. Try re-indexing: `python -m src.vectorstore --index`
4. Check Ollama is running: `ollama list`

## Summary

You're all set! 🎉

You now have a fully functional RAG system that can:
- ✓ Answer structured queries via SQL
- ✓ Answer semantic queries via vector search
- ✓ Intelligently route between methods
- ✓ Run completely offline

**Try asking your first question now!**
