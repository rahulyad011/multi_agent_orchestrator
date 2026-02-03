# Multi-Agent Orchestrator System

A comprehensive multi-agent system with a Streamlit UI that routes user requests through an orchestrator to specialized text and image processing agents via the A2A protocol.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit App                              │
│  (User Interface: Questions, Image Upload, Connection Setup) │
└────────────────────────┬──────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Orchestrator Agent (Port 8001)                 │
│  Routes requests to Text or Image Master Agents             │
└──────────────┬──────────────────────────┬────────────────────┘
               │                          │
               ▼                          ▼
┌──────────────────────────┐  ┌──────────────────────────┐
│   Text Master Agent       │  │  Image Master Agent       │
│      (Port 8002)          │  │      (Port 8003)          │
└──────┬───────────┬────────┘  └──────┬───────────┬───────┘
       │           │                   │           │
       ▼           ▼                   ▼           ▼
┌──────────┐ ┌──────────┐    ┌──────────────┐ ┌──────────────┐
│ RAG      │ │ SQL      │    │ Classification│ │ Detection    │
│ Agent    │ │ Agent    │    │ Agent         │ │ Agent        │
│(8011)    │ │(8012)    │    │(8021)         │ │(8022)        │
└──────────┘ └──────────┘    └──────────────┘ └──────────────┘
       │           │                   │
       ▼           ▼                   ▼
┌──────────┐ ┌──────────┐    ┌──────────────┐
│ Web      │ │          │    │ Caption      │
│ Search   │ │          │    │ Agent         │
│ Agent    │ │          │    │(8023)         │
│(8013)    │ │          │    │              │
└──────────┘ └──────────┘    └──────────────┘
```

## Components

### 1. Streamlit App
- User interface for asking questions and uploading images
- Connection setup to orchestrator agent
- Real-time chat interface with streaming responses

### 2. Orchestrator Agent
- Routes requests to Text or Image Master Agents
- Analyzes input to determine appropriate routing
- Port: 8001

### 3. Text Master Agent
- Routes text queries to specialized text agents:
  - **RAG Agent** (Port 8011): Document retrieval with MCP tools
  - **SQL Agent** (Port 8012): SQL generation with MCP tools
  - **Web Search Agent** (Port 8013): Web search with MCP tools
- Port: 8002

### 4. Image Master Agent
- Routes image requests to specialized image agents:
  - **Classification Agent** (Port 8021): Image categorization
  - **Detection Agent** (Port 8022): Object detection
  - **Caption Agent** (Port 8023): Image captioning
- Port: 8003

## Prerequisites

- Python 3.12 or higher
- [UV](https://github.com/astral-sh/uv) package manager (recommended)
- Google API Key (set `GOOGLE_API_KEY` environment variable)
- MCP Server running (for text agents with MCP tools)

## Installation

### Using UV (Recommended)

1. Install UV if you haven't already:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Install dependencies and sync the project:
```bash
uv sync
```

This will:
- Create a virtual environment automatically
- Install all dependencies from `pyproject.toml`
- Install the package in editable mode

### Using pip (Alternative)

```bash
pip install -e .
```

### Set Environment Variables

Create a `.env` file in the project root with your environment variables:

```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your API key
# GOOGLE_API_KEY=your-api-key
# MCP_SERVER_URL=http://localhost:10100/sse  # Optional, defaults shown
```

The `.env` file is automatically loaded by all Python modules using `python-dotenv`. The `start_all.sh` script also loads variables from `.env` if present.

**Note:** The `.env` file is gitignored, so your API keys won't be committed to version control.

## Running the System

### Quick Start: Using Shell Scripts (Easiest)

The easiest way to start all agents at once is using the provided shell scripts:

1. **Make the scripts executable** (first time only):
```bash
chmod +x start_all.sh stop_all.sh check_status.sh
```

2. **Start all agents:**
```bash
./start_all.sh
```

This script will:
- Start all sub-agents (RAG, SQL, Web Search, Classification, Detection, Caption)
- Start master agents (Text Master, Image Master)
- Start the orchestrator
- Create log files in the `logs/` directory
- Display the status and URLs of all agents

3. **Check agent status:**
```bash
./check_status.sh
```

This will show you:
- Which agents are running (by PID file and port)
- Process details for all agent processes
- Port status for all agent ports
- Quick reference commands

4. **Start the Streamlit app** (in a separate terminal):
```bash
uv run streamlit run streamlit_app.py
```

5. **Stop all agents:**
```bash
./stop_all.sh
```

**Note:** The scripts use UV automatically. Make sure you've run `uv sync` first to install dependencies.

### Manual Start: Using UV

All commands should be run from the project root directory (`multi_agent_orchestrator/`). UV will automatically use the virtual environment created during installation.

### Step 1: Start Sub-Agents

Start all sub-agents first (they need to be running before master agents):

**Text Sub-Agents:**
```bash
# Terminal 1: RAG Agent
uv run python3 -m sub_agents.rag_agent --port 8011

# Terminal 2: SQL Agent
uv run python3 -m sub_agents.sql_agent --port 8012

# Terminal 3: Web Search Agent
uv run python3 -m sub_agents.web_search_agent --port 8013
```

**Image Sub-Agents:**
```bash
# Terminal 4: Classification Agent
uv run python3 -m sub_agents.image_classification_agent --port 8021

# Terminal 5: Detection Agent
uv run python3 -m sub_agents.object_detection_agent --port 8022

# Terminal 6: Caption Agent
uv run python3 -m sub_agents.image_caption_agent --port 8023
```

### Step 2: Start Master Agents

```bash
# Terminal 7: Text Master Agent
uv run python3 -m text_master --port 8002 \
  --rag-agent-url http://localhost:8011/ \
  --sql-agent-url http://localhost:8012/ \
  --web-search-agent-url http://localhost:8013/

# Terminal 8: Image Master Agent
uv run python3 -m image_master --port 8003 \
  --classification-agent-url http://localhost:8021/ \
  --detection-agent-url http://localhost:8022/ \
  --caption-agent-url http://localhost:8023/
```

### Step 3: Start Orchestrator

```bash
# Terminal 9: Orchestrator Agent
uv run python3 -m orchestrator --port 8001 \
  --text-agent-url http://localhost:8002/ \
  --image-agent-url http://localhost:8003/
```

### Step 4: Start Streamlit App

```bash
# Terminal 10: Streamlit App
uv run streamlit run streamlit_app.py
```

### Using Python Directly (Alternative)

If you prefer to use Python directly, ensure you're in the virtual environment:

```bash
# Activate the virtual environment created by UV
source .venv/bin/activate  # On macOS/Linux
# or
.venv\Scripts\activate  # On Windows

# Then run commands with python3 -m as shown in the original instructions
python3 -m sub_agents.rag_agent --port 8011
# etc.
```

The Streamlit app will open in your browser at `http://localhost:8501`.

## Usage

1. **Connect to Orchestrator:**
   - Open the Streamlit app
   - In the sidebar, enter the orchestrator URL: `http://localhost:8001/`
   - Click "Connect"

2. **Ask Questions:**
   - Type your question in the chat input
   - The orchestrator will route to appropriate agents
   - Responses stream in real-time

3. **Upload Images:**
   - Use the file uploader to upload an image
   - Ask questions about the image
   - The orchestrator routes to image processing agents

## Configuration

### Environment Variables

Environment variables can be set in a `.env` file in the project root (recommended) or as system environment variables. The `.env` file is automatically loaded by all Python modules.

- `GOOGLE_API_KEY`: Required for Gemini API access
- `GOOGLE_GENAI_USE_VERTEXAI`: Set to "TRUE" to use Vertex AI
- `LITELLM_MODEL`: Model to use (default: `gemini/gemini-2.0-flash-exp`)
- `GEMINI_MODEL`: Model for ADK agents (default: `gemini-2.0-flash-exp`)
- `MCP_SERVER_URL`: MCP server URL for text agents (default: `http://localhost:10100/sse`)

See `.env.example` for a template.

### Port Configuration

Default ports:
- MCP Server: 10100 (Document retrieval for text agents)
- Orchestrator: 8001
- Text Master: 8002
- Image Master: 8003
- RAG Agent: 8011
- SQL Agent: 8012
- Web Search Agent: 8013
- Classification Agent: 8021
- Detection Agent: 8022
- Caption Agent: 8023

All ports can be customized via command-line arguments.

## MCP Server

The text sub-agents (RAG, SQL, Web Search) use MCP (Model Context Protocol) tools for enhanced capabilities.

### Quick Start

The MCP server is **automatically started** when you run `./start_all.sh`.

To start it manually:

```bash
# Using UV (recommended)
uv run python -m mcp_server

# Or with custom port
uv run python -m mcp_server --port 10100
```

### MCP Tools Provided

- **Document retrieval tools** (for RAG agent)
- Search documents by keyword
- Retrieve specific documents by ID
- List all available documents

### Adding Your Documents

Edit `mcp_server/server.py` to add your own documents. See [mcp_server/README.md](mcp_server/README.md) for details.

### Testing MCP Server

```bash
# Check status
curl http://localhost:10100/

# List documents
curl http://localhost:10100/documents

# Test search
curl -X POST http://localhost:10100/tools/call \
  -H "Content-Type: application/json" \
  -d '{"name": "search_documents", "arguments": {"query": "AI"}}'
```

## Features

- ✅ Multi-agent orchestration via A2A protocol
- ✅ Streamlit UI for user interaction
- ✅ Image upload and processing
- ✅ Real-time streaming responses
- ✅ MCP tool integration for text agents
- ✅ Vision capabilities for image agents
- ✅ Flexible routing based on input type

## Troubleshooting

1. **Connection Errors:**
   - Ensure all agents are running before starting the orchestrator
   - Check that ports are not already in use
   - Verify agent URLs are correct

2. **MCP Tool Errors:**
   - Ensure MCP server is running
   - Check MCP_SERVER_URL environment variable
   - Verify MCP server provides required tools

3. **API Key Issues:**
   - Verify GOOGLE_API_KEY is set in `.env` file or as environment variable
   - Check API key permissions
   - Ensure `.env` file exists and is in the project root

## 📓 Interactive Notebooks

Explore the system interactively with Jupyter notebooks! The `notebooks/` directory contains comprehensive notebooks for learning, testing, and developing with the Multi-Agent Orchestrator.

### Quick Start with Notebooks

```bash
# Install Jupyter
uv pip install jupyter notebook ipython

# Start the notebook
cd notebooks/
./start_notebook.sh
```

### Available Notebooks

- **`multi_agent_orchestrator_playground.ipynb`**: Complete interactive guide covering:
  - System architecture deep dive
  - MCP Server testing
  - Sub-agent exploration (RAG, SQL, Web Search, Image agents)
  - Master agent coordination
  - A2A protocol communication
  - End-to-end testing
  - Custom agent development

### What You Can Do

- ✅ Test individual components interactively
- ✅ Understand agent routing decisions
- ✅ Experiment with MCP tools
- ✅ Create custom agents
- ✅ Debug system behavior
- ✅ Learn A2A protocol

See [notebooks/README.md](notebooks/README.md) for setup and usage.

## License

See main project LICENSE file.

