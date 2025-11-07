"""Main entry point for RAG agent server."""

import logging
import os

import click
import uvicorn

from a2a.server.apps import A2ARESTFastAPIApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
    TransportProtocol,
)
from dotenv import load_dotenv
from .rag_agent_executor import RAGAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8011)
@click.option(
    '--mcp-server-url',
    'mcp_server_url',
    default=os.getenv('MCP_SERVER_URL', 'http://localhost:10100/sse'),
)
def main(host: str, port: int, mcp_server_url: str) -> None:
    """Run the RAG agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='rag',
            name='Document Retrieval',
            description=(
                'Retrieves information from document stores and knowledge bases '
                'using MCP tools for RAG (Retrieval-Augmented Generation).'
            ),
            tags=['rag', 'document', 'retrieval'],
            examples=[
                'Search for information about Python',
                'Find documents about machine learning',
                'Retrieve information from knowledge base',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='RAG Agent',
        description=(
            'RAG agent that uses MCP tools to retrieve information from '
            'document stores and knowledge bases.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = RAGAgentExecutor(mcp_server_url=mcp_server_url)
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting RAG agent on http://{host}:{port}')
    logger.info(f'MCP server URL: {mcp_server_url}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

