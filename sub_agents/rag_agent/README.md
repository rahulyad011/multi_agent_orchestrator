# RAG Agent Console Client

A console-based client for interacting with the RAG (Retrieval-Augmented Generation) agent using the A2A protocol.

## Setup

1. **Start the RAG agent server** (in one terminal):
   ```bash
   python -m sub_agents.rag_agent
   ```

2. **Run the console client** (in another terminal):
   ```bash
   python -m sub_agents.rag_agent.loop_client
   ```

## Usage

### Basic Interaction
- Type your questions and press Enter
- The agent will stream responses back to you
- Type `exit` to quit

### Debug Mode
- Type `debug` to toggle debug mode
- Debug mode shows the raw JSON responses from the server
- Useful for troubleshooting connection or response parsing issues

### Example Session
```
> what is an ai agent?
Response: An AI agent is an autonomous software program...

> debug
Debug mode: ON

> explain machine learning
[DEBUG] Received: {...}
Response: Machine learning is...

> exit
Goodbye!
```

## MCP Server Requirement

The RAG agent works best with an MCP (Model Context Protocol) server running for document retrieval:

- **Default MCP URL**: `http://localhost:10100/sse`
- If the MCP server is not available, the agent will still respond but without access to external documents
- Check the server logs for MCP connection status

### Quick Start: Setting Up MCP Server

**Option 1: Use the provided example server (easiest for testing):**

See [MCP_SERVER_SETUP.md](MCP_SERVER_SETUP.md) for a complete ready-to-run MCP server example.

**Option 2: Quick example (copy and run):**

1. Save this as `simple_mcp_server.py` in your project:
   ```python
   from fastapi import FastAPI
   import uvicorn
   import json
   
   app = FastAPI()
   
   DOCS = {
       "doc1": {"title": "AI Intro", "content": "AI is machine intelligence..."},
       "doc2": {"title": "ML Basics", "content": "Machine learning..."},
   }
   
   @app.get("/")
   async def root():
       return {"status": "running", "docs": len(DOCS)}
   
   @app.get("/sse")
   async def sse():
       return {"connected": True}
   
   @app.post("/tools/list")
   async def list_tools():
       return {"tools": [{"name": "search_documents"}]}
   
   @app.post("/tools/call")
   async def call_tool(request: dict):
       query = request.get("arguments", {}).get("query", "").lower()
       results = [doc for doc in DOCS.values() if query in doc["content"].lower()]
       return {"content": [{"type": "text", "text": json.dumps(results)}]}
   
   if __name__ == "__main__":
       uvicorn.run(app, host="0.0.0.0", port=10100)
   ```

2. Install FastAPI: `pip install fastapi uvicorn`

3. Run it: `python simple_mcp_server.py`

For a complete production-ready example with more features, see [MCP_SERVER_SETUP.md](MCP_SERVER_SETUP.md).

## Troubleshooting

### "No response received"
- Check if the RAG agent server is running
- Verify the server is on `http://localhost:8011`
- Check server logs for errors

### "Connection closed prematurely"
- MCP server may not be running
- Check for initialization errors in server logs
- Verify `GOOGLE_API_KEY` or `GOOGLE_GENAI_USE_VERTEXAI` is set

### "Endpoint not found"
- The A2A protocol endpoint should be `/v1/message:stream`
- This is handled automatically by the client

## Configuration

The client connects to:
- **Base URL**: `http://localhost:8011`
- **Endpoint**: `/v1/message:stream`
- **Transport**: JSON over HTTP

To change the port or host, modify the `base_url` in `loop_client.py`.

