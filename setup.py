#!/usr/bin/env python3
"""
Automated setup script for Supply Chain RAG System.

This script:
1. Checks prerequisites
2. Verifies Ollama installation
3. Pulls required models
4. Initializes the database
5. Indexes the vector store

Run: python setup.py
"""

import sys
import subprocess
import time
from pathlib import Path


def print_header(message):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {message}")
    print("=" * 70 + "\n")


def print_step(step_num, total, message):
    """Print a step indicator."""
    print(f"[{step_num}/{total}] {message}")


def run_command(command, description, check=True):
    """Run a shell command and handle errors."""
    print(f"  Running: {description}")
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            check=check,
        )
        if result.returncode == 0:
            print(f"  ✓ {description} completed successfully")
            return True
        else:
            print(f"  ✗ {description} failed")
            if result.stderr:
                print(f"  Error: {result.stderr}")
            return False
    except subprocess.CalledProcessError as e:
        print(f"  ✗ {description} failed: {e}")
        return False


def check_python_version():
    """Check if Python version is 3.10+"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"  ✗ Python 3.10+ required, but found {version.major}.{version.minor}")
        return False
    print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_ollama_installed():
    """Check if Ollama is installed."""
    result = subprocess.run(
        "ollama --version",
        shell=True,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print(f"  ✓ Ollama is installed")
        return True
    else:
        print("  ✗ Ollama is not installed")
        print("  Please install from: https://ollama.ai/")
        return False


def check_ollama_running():
    """Check if Ollama service is running."""
    result = subprocess.run(
        "ollama list",
        shell=True,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print("  ✓ Ollama service is running")
        return True
    else:
        print("  ✗ Ollama service is not running")
        print("  Please start Ollama: ollama serve")
        return False


def pull_ollama_model(model_name):
    """Pull an Ollama model."""
    print(f"  Pulling {model_name}... (this may take several minutes)")
    
    # Check if already pulled
    result = subprocess.run(
        "ollama list",
        shell=True,
        capture_output=True,
        text=True,
    )
    if model_name in result.stdout:
        print(f"  ✓ {model_name} already available")
        return True
    
    # Pull the model
    result = subprocess.run(
        f"ollama pull {model_name}",
        shell=True,
        capture_output=False,  # Show progress
        text=True,
    )
    
    if result.returncode == 0:
        print(f"  ✓ {model_name} pulled successfully")
        return True
    else:
        print(f"  ✗ Failed to pull {model_name}")
        return False


def install_dependencies():
    """Install Python dependencies."""
    print("  Installing Python packages...")
    result = subprocess.run(
        f"{sys.executable} -m pip install -r requirements.txt",
        shell=True,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print("  ✓ Dependencies installed")
        return True
    else:
        print("  ✗ Failed to install dependencies")
        print(f"  Error: {result.stderr}")
        return False


def initialize_database():
    """Initialize the SQLite database."""
    print("  Initializing database...")
    try:
        # Import and run db initialization
        sys.path.insert(0, str(Path(__file__).parent / "src"))
        from db import initialize_database as init_db
        
        init_db(force_recreate=False)
        print("  ✓ Database initialized")
        return True
    except Exception as e:
        print(f"  ✗ Failed to initialize database: {e}")
        return False


def index_vectorstore():
    """Index the vector store."""
    print("  Indexing vector store (this will take 5-10 minutes)...")
    print("  Please be patient...")
    
    result = subprocess.run(
        f"{sys.executable} -m src.vectorstore --index",
        shell=True,
        capture_output=False,  # Show progress
        text=True,
    )
    
    if result.returncode == 0:
        print("  ✓ Vector store indexed successfully")
        return True
    else:
        print("  ✗ Failed to index vector store")
        return False


def run_test_query():
    """Run a test query to verify everything works."""
    print("  Running test query...")
    try:
        sys.path.insert(0, str(Path(__file__).parent / "src"))
        from agent_qa import answer_with_router
        
        result = answer_with_router(
            "How many products are there?",
            verbose=False
        )
        
        if result["answer"]:
            print("  ✓ Test query successful!")
            print(f"  Answer: {result['answer'][:100]}...")
            return True
        else:
            print("  ✗ Test query returned no answer")
            return False
    except Exception as e:
        print(f"  ✗ Test query failed: {e}")
        return False


def main():
    """Main setup routine."""
    print_header("Supply Chain RAG System - Automated Setup")
    
    print("This script will:")
    print("  1. Check prerequisites")
    print("  2. Install dependencies")
    print("  3. Pull Ollama models")
    print("  4. Initialize database")
    print("  5. Index vector store")
    print("  6. Run verification test")
    print()
    
    input("Press Enter to continue...")
    
    total_steps = 6
    
    # Step 1: Check prerequisites
    print_header("Step 1/6: Checking Prerequisites")
    
    if not check_python_version():
        print("\n❌ Setup failed: Python version requirement not met")
        return 1
    
    if not check_ollama_installed():
        print("\n❌ Setup failed: Ollama not installed")
        return 1
    
    if not check_ollama_running():
        print("\n❌ Setup failed: Ollama not running")
        return 1
    
    # Step 2: Install dependencies
    print_header("Step 2/6: Installing Dependencies")
    
    if not install_dependencies():
        print("\n❌ Setup failed: Could not install dependencies")
        return 1
    
    # Step 3: Pull Ollama models
    print_header("Step 3/6: Pulling Ollama Models")
    
    if not pull_ollama_model("mistral"):
        print("\n❌ Setup failed: Could not pull mistral model")
        return 1
    
    if not pull_ollama_model("nomic-embed-text"):
        print("\n❌ Setup failed: Could not pull nomic-embed-text model")
        return 1
    
    # Step 4: Initialize database
    print_header("Step 4/6: Initializing Database")
    
    if not initialize_database():
        print("\n❌ Setup failed: Could not initialize database")
        return 1
    
    # Step 5: Index vector store
    print_header("Step 5/6: Indexing Vector Store")
    print("⚠️  This is the longest step and may take 5-10 minutes")
    print()
    
    if not index_vectorstore():
        print("\n❌ Setup failed: Could not index vector store")
        return 1
    
    # Step 6: Verification
    print_header("Step 6/6: Running Verification Test")
    
    if not run_test_query():
        print("\n⚠️  Setup completed but verification test failed")
        print("  You may still be able to use the system")
        return 0
    
    # Success!
    print_header("Setup Complete! 🎉")
    
    print("✓ All components installed and verified")
    print()
    print("You can now use the system:")
    print()
    print("  Terminal Interface:")
    print("    python -m src.agent_qa \"Your question here\"")
    print()
    print("  Web Interface:")
    print("    streamlit run src/ui_streamlit.py")
    print()
    print("  See QUICKSTART.md for example queries")
    print()
    
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
