"""Main entry point for Web Search agent server."""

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
from .web_search_agent_executor import WebSearchAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8013)
@click.option(
    '--mcp-server-url',
    'mcp_server_url',
    default=os.getenv('MCP_SERVER_URL', 'http://localhost:10100/sse'),
)
def main(host: str, port: int, mcp_server_url: str) -> None:
    """Run the Web Search agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='web_search',
            name='Web Search',
            description=(
                'Searches the web for current information using MCP tools '
                'to retrieve real-time data.'
            ),
            tags=['web', 'search', 'real-time'],
            examples=[
                'What is the latest news about AI?',
                'Search for information about Python',
                'Find current weather information',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Web Search Agent',
        description=(
            'Web search agent that uses MCP tools to search the web and '
            'retrieve real-time information.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = WebSearchAgentExecutor(mcp_server_url=mcp_server_url)
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting Web Search agent on http://{host}:{port}')
    logger.info(f'MCP server URL: {mcp_server_url}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

