"""Main entry point for object detection agent server."""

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
from .object_detection_agent_executor import ObjectDetectionAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8022)
def main(host: str, port: int) -> None:
    """Run the object detection agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='object_detection',
            name='Object Detection',
            description=(
                'Detects and identifies objects in images, providing object names, '
                'locations, and confidence scores.'
            ),
            tags=['image', 'detection', 'objects'],
            examples=[
                'Detect objects in this image',
                'What objects are in this image?',
                'Find all objects',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Object Detection Agent',
        description=(
            'Object detection agent that identifies and locates objects in images '
            'with confidence scores.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text', 'image'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = ObjectDetectionAgentExecutor()
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting object detection agent on http://{host}:{port}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

