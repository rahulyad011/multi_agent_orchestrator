#!/bin/bash

# Script to start all agents in the multi-agent orchestrator system
# Make sure to set GOOGLE_API_KEY environment variable before running

echo "Starting Multi-Agent Orchestrator System..."
echo "=========================================="

# Check for API key
if [ -z "$GOOGLE_API_KEY" ]; then
    echo "ERROR: GOOGLE_API_KEY environment variable is not set"
    exit 1
fi

# Function to start an agent in background
start_agent() {
    local name=$1
    local cmd=$2
    echo "Starting $name..."
    $cmd > "logs/${name}.log" 2>&1 &
    echo $! > "logs/${name}.pid"
    sleep 2
}

# Create logs directory
mkdir -p logs

# Start sub-agents
echo ""
echo "Starting Sub-Agents..."
echo "----------------------"

start_agent "rag_agent" "uv run python -m sub_agents.rag_agent --port 8011"

start_agent "sql_agent" "uv run python -m sub_agents.sql_agent --port 8012"

start_agent "web_search_agent" "uv run python -m sub_agents.web_search_agent --port 8013"

start_agent "image_classification_agent" "uv run python -m sub_agents.image_classification_agent --port 8021"

start_agent "object_detection_agent" "uv run python -m sub_agents.object_detection_agent --port 8022"

start_agent "image_caption_agent" "uv run python -m sub_agents.image_caption_agent --port 8023"

# Wait a bit for sub-agents to start
echo ""
echo "Waiting for sub-agents to initialize..."
sleep 5

# Start master agents
echo ""
echo "Starting Master Agents..."
echo "-------------------------"

start_agent "text_master" "uv run python -m text_master --port 8002 --rag-agent-url http://localhost:8011/ --sql-agent-url http://localhost:8012/ --web-search-agent-url http://localhost:8013/"

start_agent "image_master" "uv run python -m image_master --port 8003 --classification-agent-url http://localhost:8021/ --detection-agent-url http://localhost:8022/ --caption-agent-url http://localhost:8023/"

# Wait a bit for master agents to start
echo ""
echo "Waiting for master agents to initialize..."
sleep 5

# Start orchestrator
echo ""
echo "Starting Orchestrator..."
echo "------------------------"

start_agent "orchestrator" "uv run python -m orchestrator --port 8001 --text-agent-url http://localhost:8002/ --image-agent-url http://localhost:8003/"

echo ""
echo "All agents started!"
echo "==================="
echo ""
echo "Agent Status:"
echo "  - Orchestrator: http://localhost:8001/"
echo "  - Text Master: http://localhost:8002/"
echo "  - Image Master: http://localhost:8003/"
echo "  - RAG Agent: http://localhost:8011/"
echo "  - SQL Agent: http://localhost:8012/"
echo "  - Web Search Agent: http://localhost:8013/"
echo "  - Classification Agent: http://localhost:8021/"
echo "  - Detection Agent: http://localhost:8022/"
echo "  - Caption Agent: http://localhost:8023/"
echo ""
echo "To start the Streamlit app, run:"
echo "  uv run streamlit run streamlit_app.py"
echo ""
echo "To stop all agents, run:"
echo "  ./stop_all.sh"
echo ""

