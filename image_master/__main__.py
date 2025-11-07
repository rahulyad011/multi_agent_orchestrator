"""Main entry point for image master agent server."""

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
from .image_master_executor import ImageMasterAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8003)
@click.option(
    '--classification-agent-url',
    'classification_agent_url',
    default=os.getenv('CLASSIFICATION_AGENT_URL', 'http://localhost:8021/'),
)
@click.option(
    '--detection-agent-url',
    'detection_agent_url',
    default=os.getenv('DETECTION_AGENT_URL', 'http://localhost:8022/'),
)
@click.option(
    '--caption-agent-url',
    'caption_agent_url',
    default=os.getenv('CAPTION_AGENT_URL', 'http://localhost:8023/'),
)
def main(
    host: str,
    port: int,
    classification_agent_url: str,
    detection_agent_url: str,
    caption_agent_url: str,
) -> None:
    """Run the image master agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='image_routing',
            name='Image Query Routing',
            description=(
                'Routes image queries to Classification, Detection, or Caption agents '
                'based on task requirements.'
            ),
            tags=['routing', 'image'],
            examples=[
                'Classify this image',
                'Detect objects in this image',
                'Generate a caption for this image',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Image Master Agent',
        description=(
            'Image master agent that routes image requests to Classification, '
            'Detection, or Caption agents based on task analysis.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text', 'image'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = ImageMasterAgentExecutor(
        classification_agent_url, detection_agent_url, caption_agent_url
    )
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting image master agent on http://{host}:{port}')
    logger.info(f'Classification agent URL: {classification_agent_url}')
    logger.info(f'Detection agent URL: {detection_agent_url}')
    logger.info(f'Caption agent URL: {caption_agent_url}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

