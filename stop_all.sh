#!/bin/bash

# Script to stop all agents in the multi-agent orchestrator system

echo "Stopping Multi-Agent Orchestrator System..."
echo "==========================================="

if [ ! -d "logs" ]; then
    echo "No logs directory found. Agents may not be running."
    exit 0
fi

# Function to stop an agent
stop_agent() {
    local name=$1
    local pid_file="logs/${name}.pid"
    
    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")
        if ps -p $pid > /dev/null 2>&1; then
            echo "Stopping $name (PID: $pid)..."
            kill $pid
            rm "$pid_file"
        else
            echo "$name is not running (stale PID file)"
            rm "$pid_file"
        fi
    else
        echo "$name PID file not found"
    fi
}

# Stop all agents
stop_agent "orchestrator"
stop_agent "text_master"
stop_agent "image_master"
stop_agent "rag_agent"
stop_agent "sql_agent"
stop_agent "web_search_agent"
stop_agent "image_classification_agent"
stop_agent "object_detection_agent"
stop_agent "image_caption_agent"

echo ""
echo "All agents stopped!"
echo ""

