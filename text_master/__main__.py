"""Main entry point for text master agent server."""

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
from .text_master_executor import TextMasterAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8002)
@click.option(
    '--rag-agent-url',
    'rag_agent_url',
    default=os.getenv('RAG_AGENT_URL', 'http://localhost:8011/'),
)
@click.option(
    '--sql-agent-url',
    'sql_agent_url',
    default=os.getenv('SQL_AGENT_URL', 'http://localhost:8012/'),
)
@click.option(
    '--web-search-agent-url',
    'web_search_agent_url',
    default=os.getenv('WEB_SEARCH_AGENT_URL', 'http://localhost:8013/'),
)
def main(
    host: str,
    port: int,
    rag_agent_url: str,
    sql_agent_url: str,
    web_search_agent_url: str,
) -> None:
    """Run the text master agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='text_routing',
            name='Text Query Routing',
            description=(
                'Routes text queries to RAG, SQL, or Web Search agents '
                'based on query type and requirements.'
            ),
            tags=['routing', 'text'],
            examples=[
                'Search for information about Python',
                'Generate SQL query for user data',
                'What is the latest news?',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Text Master Agent',
        description=(
            'Text master agent that routes queries to RAG, SQL, '
            'or Web Search agents based on query analysis.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = TextMasterAgentExecutor(
        rag_agent_url, sql_agent_url, web_search_agent_url
    )
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting text master agent on http://{host}:{port}')
    logger.info(f'RAG agent URL: {rag_agent_url}')
    logger.info(f'SQL agent URL: {sql_agent_url}')
    logger.info(f'Web Search agent URL: {web_search_agent_url}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

