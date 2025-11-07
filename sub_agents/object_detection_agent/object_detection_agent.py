"""Object Detection Agent."""

import logging
import os
from collections.abc import AsyncIterable
from io import BytesIO
from typing import Any

from google.adk import Agent, Runner
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.adk.models.lite_llm import LiteLlm
from google.genai import types as genai_types
from PIL import Image

logger = logging.getLogger(__name__)


class ObjectDetectionAgent:
    """Object Detection Agent."""

    SUPPORTED_CONTENT_TYPES = ['text', 'text/plain', 'image']

    def __init__(self):
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the object detection agent."""
        generate_content_config = genai_types.GenerateContentConfig(
            temperature=0.0
        )
        model = os.getenv('LITELLM_MODEL', 'gemini/gemini-2.0-flash-exp')

        self.agent = Agent(
            name='ObjectDetectionAgent',
            instruction="""
            You are an Object Detection Agent specialized in detecting and 
            identifying objects in images. Your task is to analyze images and 
            provide detection results including:
            - List of detected objects
            - Location/bounding box information if possible
            - Confidence scores for each detection
            - Object counts
            
            Provide detailed detection results with object names, locations, 
            and confidence levels.
            """,
            model=LiteLlm(model=model),
            generate_content_config=generate_content_config,
            disallow_transfer_to_parent=True,
            disallow_transfer_to_peers=True,
        )

        self.runner = Runner(
            app_name=self.agent.name,
            agent=self.agent,
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )

    async def stream(
        self, query: str, session_id: str, image_bytes: bytes | None = None
    ) -> AsyncIterable[dict[str, Any]]:
        """Stream response from object detection agent."""
        if not self.agent:
            await self.initialize()

        try:
            content_parts = [genai_types.Part.from_text(text=query)]
            
            if image_bytes:
                img = Image.open(BytesIO(image_bytes))
                content_parts.append(genai_types.Part.from_image(image=img))

            content = genai_types.Content(role='user', parts=content_parts)

            async for event in self.runner.run_async(
                user_id='detection_user',
                session_id=session_id,
                new_message=content,
            ):
                if event.is_final_response():
                    response_text = '\n'.join(
                        [
                            p.text
                            for p in event.content.parts
                            if hasattr(p, 'text') and p.text
                        ]
                    )
                    yield {
                        'is_task_complete': True,
                        'require_user_input': False,
                        'content': response_text,
                    }
                    break
                else:
                    yield {
                        'is_task_complete': False,
                        'require_user_input': False,
                        'content': 'Detecting objects...',
                    }

        except Exception as e:
            logger.error(f'Error in object detection agent: {e}')
            yield {
                'is_task_complete': True,
                'require_user_input': False,
                'content': f'Error: {str(e)}',
            }

