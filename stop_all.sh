#!/bin/bash

# Script to stop all agents in the multi-agent orchestrator system

echo "Stopping Multi-Agent Orchestrator System..."
echo "==========================================="

if [ ! -d "logs" ]; then
    echo "No logs directory found. Agents may not be running."
    exit 0
fi

# Function to stop an agent by PID file
stop_agent() {
    local name=$1
    local pid_file="logs/${name}.pid"
    
    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")
        if ps -p $pid > /dev/null 2>&1; then
            echo "Stopping $name (PID: $pid)..."
            kill $pid 2>/dev/null
            # Also kill any child processes
            pkill -P $pid 2>/dev/null
            rm "$pid_file"
        else
            echo "$name is not running (stale PID file)"
            rm "$pid_file"
        fi
    else
        echo "$name PID file not found"
    fi
}

# Function to stop processes by port (fallback for orphaned processes)
stop_by_port() {
    local port=$1
    local name=$2
    local pids=$(lsof -ti :$port 2>/dev/null)
    if [ -n "$pids" ]; then
        echo "Stopping $name processes on port $port (PIDs: $pids)..."
        echo $pids | xargs kill -9 2>/dev/null
    fi
}

# Stop all agents by PID files
stop_agent "orchestrator"
stop_agent "text_master"
stop_agent "image_master"
stop_agent "rag_agent"
stop_agent "sql_agent"
stop_agent "web_search_agent"
stop_agent "image_classification_agent"
stop_agent "object_detection_agent"
stop_agent "image_caption_agent"
stop_agent "mcp_server"

# Also stop by ports (catches orphaned processes)
echo ""
echo "Checking for processes on agent ports..."
stop_by_port 10100 "mcp_server"
stop_by_port 8001 "orchestrator"
stop_by_port 8002 "text_master"
stop_by_port 8003 "image_master"
stop_by_port 8011 "rag_agent"
stop_by_port 8012 "sql_agent"
stop_by_port 8013 "web_search_agent"
stop_by_port 8021 "image_classification_agent"
stop_by_port 8022 "object_detection_agent"
stop_by_port 8023 "image_caption_agent"

echo ""
echo "All agents stopped!"
echo ""

