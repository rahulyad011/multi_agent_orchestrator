# MCP Server Setup for RAG Agent

The RAG agent uses MCP (Model Context Protocol) for document retrieval. Here's how to set up an MCP server.

## What is MCP?

MCP (Model Context Protocol) is a standard for connecting AI models to external data sources and tools. For the RAG agent, it provides document retrieval capabilities.

## Options for MCP Servers

### Option 1: Simple File-based MCP Server (Recommended for Testing)

The easiest way to get started is using a file-based MCP server that indexes local documents.

#### Setup with `mcp-server-fetch` (Simple Document Server)

1. **Install the MCP server package:**
   ```bash
   pip install mcp
   ```

2. **Create a simple MCP server** (`mcp_server.py`):
   ```python
   #!/usr/bin/env python3
   """Simple MCP server for document retrieval."""
   
   import asyncio
   from mcp.server import Server
   from mcp.server.stdio import stdio_server
   from mcp.types import Tool, TextContent
   
   # Sample document store
   DOCUMENTS = {
       "doc1": "Artificial Intelligence (AI) is the simulation of human intelligence by machines.",
       "doc2": "Machine learning is a subset of AI that enables systems to learn from data.",
       "doc3": "Neural networks are computing systems inspired by biological neural networks.",
   }
   
   async def serve():
       server = Server("document-server")
       
       @server.list_tools()
       async def list_tools():
           return [
               Tool(
                   name="search_documents",
                   description="Search documents by keyword",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "query": {"type": "string", "description": "Search query"}
                       },
                       "required": ["query"]
                   }
               ),
               Tool(
                   name="get_document",
                   description="Get a specific document by ID",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "doc_id": {"type": "string", "description": "Document ID"}
                       },
                       "required": ["doc_id"]
                   }
               )
           ]
       
       @server.call_tool()
       async def call_tool(name: str, arguments: dict):
           if name == "search_documents":
               query = arguments["query"].lower()
               results = []
               for doc_id, content in DOCUMENTS.items():
                   if query in content.lower():
                       results.append(f"{doc_id}: {content}")
               
               return [TextContent(
                   type="text",
                   text="\n\n".join(results) if results else "No documents found"
               )]
           
           elif name == "get_document":
               doc_id = arguments["doc_id"]
               content = DOCUMENTS.get(doc_id, "Document not found")
               return [TextContent(type="text", text=content)]
           
           return [TextContent(type="text", text="Unknown tool")]
       
       async with stdio_server() as streams:
           await server.run(
               streams[0], streams[1], server.create_initialization_options()
           )
   
   if __name__ == "__main__":
       asyncio.run(serve())
   ```

3. **Run the MCP server:**
   ```bash
   python mcp_server.py
   ```

### Option 2: Using MCP with SSE (Server-Sent Events)

For production use, you'll want an HTTP-based MCP server with SSE:

1. **Create an SSE-based MCP server** (`mcp_sse_server.py`):
   ```python
   #!/usr/bin/env python3
   """MCP server with SSE support for document retrieval."""
   
   from fastapi import FastAPI
   from fastapi.responses import StreamingResponse
   import json
   import asyncio
   
   app = FastAPI()
   
   # Sample document store
   DOCUMENTS = {
       "doc1": {
           "id": "doc1",
           "title": "Introduction to AI",
           "content": "Artificial Intelligence (AI) is the simulation of human intelligence processes by machines, especially computer systems. These processes include learning, reasoning, and self-correction."
       },
       "doc2": {
           "id": "doc2",
           "title": "Machine Learning Basics",
           "content": "Machine learning is a subset of AI that provides systems the ability to automatically learn and improve from experience without being explicitly programmed."
       },
       "doc3": {
           "id": "doc3",
           "title": "Neural Networks",
           "content": "Neural networks are computing systems vaguely inspired by the biological neural networks that constitute animal brains. They learn to perform tasks by considering examples."
       },
   }
   
   @app.get("/")
   async def root():
       return {"message": "MCP Document Server", "status": "running"}
   
   @app.get("/sse")
   async def sse_endpoint():
       async def event_generator():
           # Send initial connection message
           yield f"data: {json.dumps({'type': 'connected', 'message': 'MCP server connected'})}\n\n"
           
           # Keep connection alive
           while True:
               await asyncio.sleep(30)
               yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
       
       return StreamingResponse(event_generator(), media_type="text/event-stream")
   
   @app.post("/tools/list")
   async def list_tools():
       return {
           "tools": [
               {
                   "name": "search_documents",
                   "description": "Search documents by keyword and return relevant results",
                   "inputSchema": {
                       "type": "object",
                       "properties": {
                           "query": {
                               "type": "string",
                               "description": "Search query keywords"
                           },
                           "limit": {
                               "type": "integer",
                               "description": "Maximum number of results",
                               "default": 5
                           }
                       },
                       "required": ["query"]
                   }
               },
               {
                   "name": "get_document",
                   "description": "Retrieve a specific document by its ID",
                   "inputSchema": {
                       "type": "object",
                       "properties": {
                           "doc_id": {
                               "type": "string",
                               "description": "Unique document identifier"
                           }
                       },
                       "required": ["doc_id"]
                   }
               },
               {
                   "name": "list_documents",
                   "description": "List all available documents",
                   "inputSchema": {
                       "type": "object",
                       "properties": {}
                   }
               }
           ]
       }
   
   @app.post("/tools/call")
   async def call_tool(request: dict):
       tool_name = request.get("name")
       arguments = request.get("arguments", {})
       
       if tool_name == "search_documents":
           query = arguments.get("query", "").lower()
           limit = arguments.get("limit", 5)
           results = []
           
           for doc_id, doc in DOCUMENTS.items():
               if query in doc["content"].lower() or query in doc["title"].lower():
                   results.append({
                       "id": doc_id,
                       "title": doc["title"],
                       "content": doc["content"],
                       "relevance": "high" if query in doc["title"].lower() else "medium"
                   })
           
           results = results[:limit]
           
           return {
               "content": [{
                   "type": "text",
                   "text": json.dumps({
                       "results": results,
                       "total_found": len(results),
                       "query": query
                   }, indent=2)
               }]
           }
       
       elif tool_name == "get_document":
           doc_id = arguments.get("doc_id")
           doc = DOCUMENTS.get(doc_id)
           
           if doc:
               return {
                   "content": [{
                       "type": "text",
                       "text": json.dumps(doc, indent=2)
                   }]
               }
           else:
               return {
                   "content": [{
                       "type": "text",
                       "text": f"Document '{doc_id}' not found"
                   }]
               }
       
       elif tool_name == "list_documents":
           doc_list = [
               {"id": doc_id, "title": doc["title"]}
               for doc_id, doc in DOCUMENTS.items()
           ]
           
           return {
               "content": [{
                   "type": "text",
                   "text": json.dumps({
                       "documents": doc_list,
                       "total": len(doc_list)
                   }, indent=2)
               }]
           }
       
       return {
           "content": [{
               "type": "text",
               "text": f"Unknown tool: {tool_name}"
           }]
       }
   
   if __name__ == "__main__":
       import uvicorn
       print("Starting MCP Document Server on http://localhost:10100")
       print("SSE endpoint: http://localhost:10100/sse")
       uvicorn.run(app, host="0.0.0.0", port=10100)
   ```

2. **Install FastAPI:**
   ```bash
   pip install fastapi uvicorn
   ```

3. **Run the SSE MCP server:**
   ```bash
   python mcp_sse_server.py
   ```

   The server will start on `http://localhost:10100/sse` (the default URL the RAG agent expects).

### Option 3: Using Existing MCP Servers

You can also use pre-built MCP servers:

- **Filesystem MCP Server**: https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem
- **SQLite MCP Server**: https://github.com/modelcontextprotocol/servers/tree/main/src/sqlite
- **Brave Search MCP Server**: https://github.com/modelcontextprotocol/servers/tree/main/src/brave-search

## Testing Your MCP Server

1. **Test the SSE endpoint:**
   ```bash
   curl http://localhost:10100/sse
   ```

2. **Test tool listing:**
   ```bash
   curl -X POST http://localhost:10100/tools/list
   ```

3. **Test search:**
   ```bash
   curl -X POST http://localhost:10100/tools/call \
     -H "Content-Type: application/json" \
     -d '{"name": "search_documents", "arguments": {"query": "AI"}}'
   ```

## Using with RAG Agent

1. **Start your MCP server** (on port 10100 by default)

2. **Set the MCP server URL** (optional if using default):
   ```bash
   export MCP_SERVER_URL=http://localhost:10100/sse
   ```

3. **Start the RAG agent:**
   ```bash
   python -m sub_agents.rag_agent
   ```

4. **Use the console client:**
   ```bash
   python -m sub_agents.rag_agent.loop_client
   ```

Now when you ask questions, the RAG agent will use the MCP server to retrieve relevant documents!

## Adding Your Own Documents

To add your own documents to the simple server:

1. Edit `mcp_sse_server.py`
2. Add documents to the `DOCUMENTS` dictionary:
   ```python
   DOCUMENTS = {
       "doc1": {
           "id": "doc1",
           "title": "Your Document Title",
           "content": "Your document content here..."
       },
       # Add more documents...
   }
   ```
3. Restart the MCP server

## Advanced: Using Vector Databases

For production RAG systems, consider using vector databases:

- **Chroma**: https://www.trychroma.com/
- **Pinecone**: https://www.pinecone.io/
- **Weaviate**: https://weaviate.io/

These can be integrated with MCP for semantic search capabilities.

## Troubleshooting

1. **RAG agent can't connect to MCP server:**
   - Check that the MCP server is running: `curl http://localhost:10100/`
   - Verify the URL matches: `MCP_SERVER_URL=http://localhost:10100/sse`

2. **No documents returned:**
   - Check your search queries match document content
   - Verify documents are in the `DOCUMENTS` dictionary
   - Look at MCP server logs for errors

3. **RAG agent works without MCP:**
   - This is expected! The agent will respond with general knowledge
   - It just won't be able to retrieve specific documents

