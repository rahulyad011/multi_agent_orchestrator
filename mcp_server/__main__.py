"""Main entry point for MCP document server."""

import logging
import uvicorn
import click

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost', help='Host to bind to')
@click.option('--port', 'port', default=10100, help='Port to listen on')
def main(host: str, port: int) -> None:
    """Run the MCP document server."""
    from .server import DOCUMENTS
    
    print("=" * 60)
    print("MCP Document Server for RAG Agent")
    print("=" * 60)
    print(f"Starting server on http://{host}:{port}")
    print(f"SSE endpoint: http://{host}:{port}/sse")
    print(f"Total documents: {len(DOCUMENTS)}")
    print("\nAvailable documents:")
    for doc_id, doc in DOCUMENTS.items():
        print(f"  - {doc_id}: {doc['title']}")
    print("\nTo add your own documents, edit mcp_server/server.py")
    print("=" * 60)
    
    uvicorn.run(
        "mcp_server.server:app",
        host=host,
        port=port,
        log_level="info"
    )


if __name__ == '__main__':
    main()

