#!/usr/bin/env python3
"""
Simple MCP Document Server for RAG Agent
Provides document search and retrieval capabilities via MCP protocol.

Usage:
    python mcp_document_server.py

The server will start on http://localhost:10100
SSE endpoint: http://localhost:10100/sse (used by RAG agent)
"""

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import json
import asyncio
from datetime import datetime

app = FastAPI(
    title="MCP Document Server",
    description="Document retrieval server for RAG Agent using MCP protocol",
    version="1.0.0"
)

# Sample document store - Add your own documents here!
DOCUMENTS = {
    "doc_ai_intro": {
        "id": "doc_ai_intro",
        "title": "Introduction to Artificial Intelligence",
        "content": """Artificial Intelligence (AI) refers to the simulation of human intelligence 
        in machines that are programmed to think and act like humans. AI systems can perform tasks 
        such as visual perception, speech recognition, decision-making, and language translation. 
        Modern AI is powered by machine learning algorithms that learn from data.""",
        "category": "AI Basics",
        "created": "2024-01-01"
    },
    "doc_ml_basics": {
        "id": "doc_ml_basics",
        "title": "Machine Learning Fundamentals",
        "content": """Machine Learning (ML) is a subset of artificial intelligence that provides 
        systems the ability to automatically learn and improve from experience without being 
        explicitly programmed. ML focuses on developing computer programs that can access data 
        and use it to learn for themselves. The process includes training models on data, 
        evaluating their performance, and making predictions.""",
        "category": "Machine Learning",
        "created": "2024-01-02"
    },
    "doc_neural_networks": {
        "id": "doc_neural_networks",
        "title": "Neural Networks Explained",
        "content": """Neural networks are computing systems inspired by biological neural networks 
        that constitute animal brains. They consist of interconnected nodes (neurons) organized 
        in layers. Information flows from input layer through hidden layers to output layer. 
        Deep learning uses neural networks with many layers to learn hierarchical representations 
        of data. Common applications include image recognition, natural language processing, 
        and game playing.""",
        "category": "Deep Learning",
        "created": "2024-01-03"
    },
    "doc_nlp": {
        "id": "doc_nlp",
        "title": "Natural Language Processing Overview",
        "content": """Natural Language Processing (NLP) is a branch of artificial intelligence 
        that helps computers understand, interpret and manipulate human language. NLP draws from 
        many disciplines including computer science and computational linguistics. Modern NLP 
        uses transformer models like BERT and GPT to achieve state-of-the-art results in tasks 
        such as text classification, named entity recognition, machine translation, and question 
        answering.""",
        "category": "NLP",
        "created": "2024-01-04"
    },
    "doc_computer_vision": {
        "id": "doc_computer_vision",
        "title": "Computer Vision Fundamentals",
        "content": """Computer Vision is a field of artificial intelligence that trains computers 
        to interpret and understand the visual world. Using digital images from cameras and videos, 
        machines can accurately identify and classify objects, and react to what they see. 
        Convolutional Neural Networks (CNNs) are the backbone of modern computer vision systems. 
        Applications include facial recognition, autonomous vehicles, medical image analysis, 
        and augmented reality.""",
        "category": "Computer Vision",
        "created": "2024-01-05"
    },
}


@app.get("/")
async def root():
    """Health check and server info."""
    return {
        "server": "MCP Document Server",
        "status": "running",
        "version": "1.0.0",
        "total_documents": len(DOCUMENTS),
        "endpoints": {
            "sse": "/sse",
            "list_tools": "/tools/list",
            "call_tool": "/tools/call",
            "documents": "/documents"
        }
    }


@app.get("/sse")
async def sse_endpoint():
    """SSE endpoint for MCP protocol connection."""
    async def event_generator():
        # Send initial connection message
        connection_msg = {
            "type": "connection",
            "status": "connected",
            "server": "MCP Document Server",
            "timestamp": datetime.now().isoformat()
        }
        yield f"data: {json.dumps(connection_msg)}\n\n"
        
        # Keep connection alive with heartbeats
        while True:
            await asyncio.sleep(30)
            heartbeat = {
                "type": "heartbeat",
                "timestamp": datetime.now().isoformat()
            }
            yield f"data: {json.dumps(heartbeat)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.get("/documents")
async def list_all_documents():
    """List all available documents (for debugging)."""
    return {
        "total": len(DOCUMENTS),
        "documents": [
            {
                "id": doc["id"],
                "title": doc["title"],
                "category": doc["category"]
            }
            for doc in DOCUMENTS.values()
        ]
    }


@app.post("/tools/list")
async def list_tools():
    """List available MCP tools."""
    return {
        "tools": [
            {
                "name": "search_documents",
                "description": "Search documents by keyword and return relevant results with full content",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query keywords"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results to return",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_document",
                "description": "Retrieve a specific document by its unique ID",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doc_id": {
                            "type": "string",
                            "description": "Unique document identifier (e.g., 'doc_ai_intro')"
                        }
                    },
                    "required": ["doc_id"]
                }
            },
            {
                "name": "list_documents",
                "description": "List all available documents with their IDs and titles",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            }
        ]
    }


@app.post("/tools/call")
async def call_tool(request: dict):
    """Execute an MCP tool."""
    tool_name = request.get("name")
    arguments = request.get("arguments", {})
    
    print(f"[MCP] Tool called: {tool_name} with arguments: {arguments}")
    
    if tool_name == "search_documents":
        query = arguments.get("query", "").lower()
        limit = arguments.get("limit", 5)
        
        # Search in title and content
        results = []
        for doc_id, doc in DOCUMENTS.items():
            title_match = query in doc["title"].lower()
            content_match = query in doc["content"].lower()
            
            if title_match or content_match:
                results.append({
                    "id": doc_id,
                    "title": doc["title"],
                    "content": doc["content"],
                    "category": doc["category"],
                    "relevance": "high" if title_match else "medium"
                })
        
        # Sort by relevance and limit results
        results.sort(key=lambda x: 0 if x["relevance"] == "high" else 1)
        results = results[:limit]
        
        response_text = json.dumps({
            "query": query,
            "total_found": len(results),
            "results": results
        }, indent=2)
        
        print(f"[MCP] Search returned {len(results)} results")
        
        return {
            "content": [{
                "type": "text",
                "text": response_text
            }]
        }
    
    elif tool_name == "get_document":
        doc_id = arguments.get("doc_id")
        doc = DOCUMENTS.get(doc_id)
        
        if doc:
            print(f"[MCP] Retrieved document: {doc_id}")
            return {
                "content": [{
                    "type": "text",
                    "text": json.dumps(doc, indent=2)
                }]
            }
        else:
            print(f"[MCP] Document not found: {doc_id}")
            return {
                "content": [{
                    "type": "text",
                    "text": f"Document '{doc_id}' not found. Available IDs: {list(DOCUMENTS.keys())}"
                }]
            }
    
    elif tool_name == "list_documents":
        doc_list = [
            {
                "id": doc["id"],
                "title": doc["title"],
                "category": doc["category"]
            }
            for doc in DOCUMENTS.values()
        ]
        
        print(f"[MCP] Listed {len(doc_list)} documents")
        
        return {
            "content": [{
                "type": "text",
                "text": json.dumps({
                    "total": len(doc_list),
                    "documents": doc_list
                }, indent=2)
            }]
        }
    
    print(f"[MCP] Unknown tool: {tool_name}")
    return {
        "content": [{
            "type": "text",
            "text": f"Unknown tool: {tool_name}"
        }]
    }


# This module is now run via: python -m mcp_server
# or: uv run python -m mcp_server

