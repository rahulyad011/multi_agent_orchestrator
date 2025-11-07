"""Image Classification Agent."""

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


class ImageClassificationAgent:
    """Image Classification Agent."""

    SUPPORTED_CONTENT_TYPES = ['text', 'text/plain', 'image']

    def __init__(self):
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the image classification agent."""
        generate_content_config = genai_types.GenerateContentConfig(
            temperature=0.0
        )
        model = os.getenv('LITELLM_MODEL', 'gemini/gemini-2.0-flash-exp')

        self.agent = Agent(
            name='ImageClassificationAgent',
            instruction="""
            You are an Image Classification Agent specialized in categorizing and 
            classifying images. Your task is to analyze images and provide 
            classification results including:
            - Main category/type of the image
            - Sub-categories if applicable
            - Confidence levels
            - Relevant tags or labels
            
            Provide clear, structured classification results with categories and 
            confidence scores.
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
        """Stream response from image classification agent."""
        if not self.agent:
            await self.initialize()

        try:
            content_parts = [genai_types.Part.from_text(text=query)]
            
            if image_bytes:
                img = Image.open(BytesIO(image_bytes))
                content_parts.append(genai_types.Part.from_image(image=img))

            content = genai_types.Content(role='user', parts=content_parts)

            async for event in self.runner.run_async(
                user_id='classification_user',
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
                        'content': 'Classifying image...',
                    }

        except Exception as e:
            logger.error(f'Error in image classification agent: {e}')
            yield {
                'is_task_complete': True,
                'require_user_input': False,
                'content': f'Error: {str(e)}',
            }

