# MCP Document Server

A Model Context Protocol (MCP) server for document retrieval, designed to work with the RAG agent.

## Quick Start with UV

### Option 1: Run directly

```bash
uv run python -m mcp_server
```

### Option 2: Run with custom port

```bash
uv run python -m mcp_server --port 10100 --host localhost
```

### Option 3: Start with all agents

The MCP server is automatically started when you run:

```bash
./start_all.sh
```

## Usage Examples

### Check server status

```bash
curl http://localhost:10100/
```

### List all documents

```bash
curl http://localhost:10100/documents
```

### Search documents

```bash
curl -X POST http://localhost:10100/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "search_documents",
    "arguments": {
      "query": "machine learning",
      "limit": 3
    }
  }'
```

### Get specific document

```bash
curl -X POST http://localhost:10100/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "get_document",
    "arguments": {
      "doc_id": "doc_ai_intro"
    }
  }'
```

## Adding Your Own Documents

Edit `mcp_server/server.py` and add documents to the `DOCUMENTS` dictionary:

```python
DOCUMENTS = {
    "my_custom_doc": {
        "id": "my_custom_doc",
        "title": "My Custom Document",
        "content": "Your document content goes here...",
        "category": "Custom Category",
        "created": "2024-01-10"
    },
    # ... existing documents ...
}
```

Then restart the server:

```bash
# If running standalone
uv run python -m mcp_server

# If using start_all.sh, restart all agents
./stop_all.sh
./start_all.sh
```

## Available Tools

The MCP server provides three tools:

1. **search_documents** - Search by keyword
2. **get_document** - Retrieve by ID
3. **list_documents** - List all available documents

## Integration with RAG Agent

The RAG agent automatically connects to the MCP server at:
- **Default URL**: `http://localhost:10100/sse`

You can change this by setting the `MCP_SERVER_URL` environment variable:

```bash
export MCP_SERVER_URL=http://localhost:10100/sse
```

Or in your `.env` file:

```
MCP_SERVER_URL=http://localhost:10100/sse
```

## Testing with RAG Agent

1. **Start MCP server:**
   ```bash
   uv run python -m mcp_server
   ```

2. **Start RAG agent** (in another terminal):
   ```bash
   uv run python -m sub_agents.rag_agent
   ```

3. **Use the console client** (in another terminal):
   ```bash
   uv run python -m sub_agents.rag_agent.loop_client
   ```

4. **Ask a question:**
   ```
   > What is artificial intelligence?
   ```

The RAG agent will use the MCP server to retrieve relevant documents!

## Default Documents

The server comes with 5 sample documents:
- Introduction to Artificial Intelligence
- Machine Learning Fundamentals
- Neural Networks Explained
- Natural Language Processing Overview
- Computer Vision Fundamentals

## Architecture

```
┌─────────────────┐
│   RAG Agent     │
│   (Port 8011)   │
└────────┬────────┘
         │ MCP Protocol
         │ (SSE/HTTP)
         ▼
┌─────────────────┐
│  MCP Server     │
│  (Port 10100)   │
│                 │
│  - SSE: /sse    │
│  - Tools: /tools│
│  - Docs: /docs  │
└─────────────────┘
```

## Logs

When started with `start_all.sh`, logs are saved to:
- `logs/mcp_server.log` - Server output and requests
- `logs/mcp_server.pid` - Process ID for stopping

## Troubleshooting

### Port already in use

```bash
# Find what's using port 10100
lsof -i :10100

# Kill the process
kill -9 <PID>
```

### RAG agent can't connect

1. Check MCP server is running: `curl http://localhost:10100/`
2. Check the URL in RAG agent matches: `http://localhost:10100/sse`
3. Check logs: `tail -f logs/mcp_server.log`

### No documents returned

1. Verify documents exist: `curl http://localhost:10100/documents`
2. Test search directly: See "Search documents" example above
3. Check query matches document content

## Advanced Configuration

### Custom Port

```bash
uv run python -m mcp_server --port 9000
```

Then update RAG agent:

```bash
export MCP_SERVER_URL=http://localhost:9000/sse
uv run python -m sub_agents.rag_agent
```

### Remote Access

```bash
uv run python -m mcp_server --host 0.0.0.0 --port 10100
```

**Warning:** Only expose to trusted networks!

## Development

To modify the server behavior, edit:
- `mcp_server/server.py` - Main server logic and documents
- `mcp_server/__main__.py` - CLI and startup
- `mcp_server/__init__.py` - Module exports

