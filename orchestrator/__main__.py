"""Main entry point for orchestrator agent server."""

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
from .orchestrator_executor import OrchestratorAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8001)
@click.option(
    '--text-agent-url',
    'text_agent_url',
    default=os.getenv('TEXT_AGENT_URL', 'http://localhost:8002/'),
)
@click.option(
    '--image-agent-url',
    'image_agent_url',
    default=os.getenv('IMAGE_AGENT_URL', 'http://localhost:8003/'),
)
def main(host: str, port: int, text_agent_url: str, image_agent_url: str) -> None:
    """Run the orchestrator agent server."""
    # Verify API key
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='orchestration',
            name='Request Routing',
            description=(
                'Routes user requests to appropriate text or image processing agents '
                'based on input type and content analysis.'
            ),
            tags=['orchestration', 'routing'],
            examples=[
                'What is the weather today?',
                'Classify this image',
                'Search for information about Python',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Orchestrator Agent',
        description=(
            'Orchestrator agent that routes user requests to text or image '
            'processing agents based on input analysis.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text', 'image'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = OrchestratorAgentExecutor(text_agent_url, image_agent_url)
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting orchestrator agent on http://{host}:{port}')
    logger.info(f'Text agent URL: {text_agent_url}')
    logger.info(f'Image agent URL: {image_agent_url}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

