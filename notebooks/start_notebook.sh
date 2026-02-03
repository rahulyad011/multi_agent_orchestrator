#!/bin/bash
# Quick start script for Jupyter Notebook

set -e

echo "🚀 Starting Jupyter Notebook for Multi-Agent Orchestrator"
echo "========================================================"

# Check if we're in the notebooks directory
if [ ! -f "multi_agent_orchestrator_playground.ipynb" ]; then
    echo "❌ Error: Please run this script from the notebooks/ directory"
    exit 1
fi

# Check if jupyter is installed
if ! command -v jupyter &> /dev/null; then
    echo "📦 Jupyter not found. Installing..."
    if command -v uv &> /dev/null; then
        uv pip install jupyter notebook ipython
    else
        pip install jupyter notebook ipython
    fi
fi

# Check if .env file exists
if [ ! -f "../.env" ]; then
    echo "⚠️  Warning: .env file not found in project root"
    echo "Please create a .env file with your GOOGLE_API_KEY"
    echo ""
fi

# Check if agents are running
echo ""
echo "🏥 Checking if agents are running..."
if curl -s http://localhost:8001/ > /dev/null 2>&1; then
    echo "✅ Orchestrator is running"
else
    echo "⚠️  Orchestrator is not running"
    echo "   Start agents with: cd .. && ./start_all.sh"
fi

echo ""
echo "📓 Launching Jupyter Notebook..."
echo "   The notebook will open in your browser"
echo "   Press Ctrl+C to stop the server"
echo ""

# Launch Jupyter
cd ..
jupyter notebook notebooks/multi_agent_orchestrator_playground.ipynb
