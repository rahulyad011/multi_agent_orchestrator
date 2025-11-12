#!/bin/bash

# Script to check the status of all agents in the multi-agent orchestrator system

echo "Multi-Agent Orchestrator System Status"
echo "======================================="
echo ""

# Function to check agent status
check_agent() {
    local name=$1
    local port=$2
    local pid_file="logs/${name}.pid"
    
    printf "  %-30s (port %-4s): " "$name" "$port"
    
    # Check PID file
    local pid=""
    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")
        if ps -p $pid > /dev/null 2>&1; then
            printf "✓ Running (PID: %-6s) " "$pid"
        else
            printf "✗ Stale PID file "
        fi
    else
        printf "✗ No PID file "
    fi
    
    # Check port
    local port_pid=$(lsof -ti :$port 2>/dev/null | head -1)
    if [ -n "$port_pid" ]; then
        printf "✓ Port in use (PID: %s)\n" "$port_pid"
    else
        printf "✗ Port not in use\n"
    fi
}

echo "Agent Status:"
echo "------------"
check_agent "orchestrator" "8001"
check_agent "text_master" "8002"
check_agent "image_master" "8003"
check_agent "rag_agent" "8011"
check_agent "sql_agent" "8012"
check_agent "web_search_agent" "8013"
check_agent "image_classification_agent" "8021"
check_agent "object_detection_agent" "8022"
check_agent "image_caption_agent" "8023"

echo ""
echo "Process Details:"
echo "---------------"
ps aux | grep -E "(orchestrator|text_master|image_master|rag_agent|sql_agent|web_search_agent|image_classification|object_detection|image_caption)" | grep -v grep | grep python | while read line; do
    echo "  $line"
done

echo ""
echo "Port Status:"
echo "-----------"
for port in 8001 8002 8003 8011 8012 8013 8021 8022 8023; do
    port_info=$(lsof -i :$port 2>/dev/null | tail -1)
    if [ -n "$port_info" ]; then
        echo "  Port $port: $port_info"
    fi
done

echo ""
echo "Quick Commands:"
echo "--------------"
echo "  View all agent processes: ps aux | grep -E '(orchestrator|text_master|image_master|rag_agent|sql_agent|web_search_agent|image_classification|object_detection|image_caption)' | grep python"
echo "  Check specific port: lsof -i :8001"
echo "  Stop all agents: ./stop_all.sh"
echo "  Start all agents: ./start_all.sh"

