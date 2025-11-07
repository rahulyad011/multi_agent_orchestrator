"""Main entry point for image caption agent server."""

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
from .image_caption_agent_executor import ImageCaptionAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option('--host', 'host', default='localhost')
@click.option('--port', 'port', default=8023)
def main(host: str, port: int) -> None:
    """Run the image caption agent server."""
    if os.getenv('GOOGLE_GENAI_USE_VERTEXAI') != 'TRUE' and not os.getenv(
        'GOOGLE_API_KEY'
    ):
        raise ValueError(
            'GOOGLE_API_KEY environment variable not set and '
            'GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
        )

    skills = [
        AgentSkill(
            id='image_caption',
            name='Image Captioning',
            description=(
                'Generates detailed, descriptive captions for images, providing '
                'comprehensive descriptions of scenes, objects, and context.'
            ),
            tags=['image', 'caption', 'description'],
            examples=[
                'Generate a caption for this image',
                'Describe this image',
                'What is in this image?',
            ],
        ),
    ]

    agent_card = AgentCard(
        name='Image Caption Agent',
        description=(
            'Image caption agent that generates detailed, descriptive captions '
            'for images with contextual information.'
        ),
        url=f'http://{host}:{port}/',
        version='1.0.0',
        default_input_modes=['text', 'image'],
        default_output_modes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=skills,
        preferred_transport=TransportProtocol.http_json,
    )

    executor = ImageCaptionAgentExecutor()
    request_handler = DefaultRequestHandler(
        agent_executor=executor, task_store=InMemoryTaskStore()
    )

    server = A2ARESTFastAPIApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    logger.info(f'Starting image caption agent on http://{host}:{port}')

    uvicorn.run(server.build(), host=host, port=port)


if __name__ == '__main__':
    main()

