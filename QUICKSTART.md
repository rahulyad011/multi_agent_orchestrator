# Quick Start Guide

Get the Multi-Agent Orchestrator system running in 3 simple steps!

## Prerequisites

- Python 3.12+
- UV package manager
- Google API Key

## Step 1: Install Dependencies

```bash
# Install UV if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install project dependencies
uv sync
```

## Step 2: Set Up Environment

```bash
# Copy the example .env file
cp .env.example .env

# Edit .env and add your Google API key
# nano .env or use your favorite editor
echo "GOOGLE_API_KEY=your_actual_api_key_here" >> .env
```

## Step 3: Start Everything

```bash
# Make scripts executable (first time only)
chmod +x start_all.sh stop_all.sh check_status.sh

# Start all agents and MCP server
./start_all.sh
```

That's it! The system will start:
- MCP Document Server (port 10100)
- All sub-agents (RAG, SQL, Web Search, Image agents)
- Master agents (Text Master, Image Master)
- Orchestrator agent

## Using the RAG Agent Console

In a new terminal:

```bash
# Start the console client
uv run python -m sub_agents.rag_agent.loop_client
```

Try asking:
- "What is artificial intelligence?"
- "Tell me about machine learning"
- "Explain neural networks"

## Using the Streamlit UI

In a new terminal:

```bash
# Start the Streamlit app
uv run streamlit run streamlit_app.py
```

Open your browser to http://localhost:8501 and:
1. Connect to orchestrator at `http://localhost:8001/`
2. Ask questions or upload images!

## Stopping Everything

```bash
./stop_all.sh
```

## What's Running?

Check status anytime:

```bash
./check_status.sh
```

## Next Steps

- **Add your documents**: Edit `mcp_server/server.py` to add custom documents
- **Test MCP server**: `curl http://localhost:10100/documents`
- **View logs**: Check `logs/` directory for agent outputs
- **Read docs**:
  - [Full README](README.md) - Complete documentation
  - [RAG Agent Guide](sub_agents/rag_agent/README.md) - RAG console client
  - [MCP Server Guide](mcp_server/README.md) - Document server setup

## Troubleshooting

### "GOOGLE_API_KEY not set"
Make sure you created `.env` file with your API key:
```bash
echo "GOOGLE_API_KEY=your_key" > .env
```

### Port already in use
```bash
# Stop everything and try again
./stop_all.sh
./start_all.sh
```

### Agent not responding
```bash
# Check logs for errors
tail -f logs/rag_agent.log
tail -f logs/mcp_server.log
```

### Need help?
Check the full [README.md](README.md) for detailed troubleshooting.

## Quick Commands Reference

```bash
# Start everything
./start_all.sh

# Stop everything
./stop_all.sh

# Check status
./check_status.sh

# RAG console
uv run python -m sub_agents.rag_agent.loop_client

# Streamlit UI
uv run streamlit run streamlit_app.py

# MCP server standalone
uv run python -m mcp_server

# View logs
tail -f logs/rag_agent.log
```

Enjoy your multi-agent system! 🚀

