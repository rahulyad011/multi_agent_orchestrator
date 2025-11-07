"""Main entry point for image classification agent server."""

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
from .image_classification_agent_executor import ImageClassificationAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8021)
def main(host: str, port: int) -> None:
    """Run the image classification agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='image_classification',
            name='Image Classification',
            description=(
                'Classifies and categorizes images, providing category labels, '
                'sub-categories, and confidence scores.'
            ),
            tags=['image', 'classification', 'categorization'],
            examples=[
                'Classify this image',
                'What category does this image belong to?',
                'Categorize the image',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Image Classification Agent',
        description=(
            'Image classification agent that categorizes images and provides '
            'classification results with confidence scores.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text', 'image'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = ImageClassificationAgentExecutor()
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting image classification agent on http://{host}:{port}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

