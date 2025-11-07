"""Main entry point for SQL agent server."""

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
from .sql_agent_executor import SQLAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8012)
@click.option(
    '--mcp-server-url',
    'mcp_server_url',
    default=os.getenv('MCP_SERVER_URL', 'http://localhost:10100/sse'),
)
def main(host: str, port: int, mcp_server_url: str) -> None:
    """Run the SQL agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='sql',
            name='SQL Generation',
            description=(
                'Generates and executes SQL queries using MCP tools for '
                'database interactions.'
            ),
            tags=['sql', 'database', 'query'],
            examples=[
                'Generate SQL to find all users',
                'Query the database for sales data',
                'Create a query to join tables',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='SQL Agent',
        description=(
            'SQL generation agent that uses MCP tools to generate and execute '
            'SQL queries based on natural language requests.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = SQLAgentExecutor(mcp_server_url=mcp_server_url)
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting SQL agent on http://{host}:{port}')
    logger.info(f'MCP server URL: {mcp_server_url}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

