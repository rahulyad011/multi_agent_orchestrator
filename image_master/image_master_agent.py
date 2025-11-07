"""Image master agent that routes to classification, detection, and caption agents."""

import asyncio
import logging
import os
import uuid
from typing import Any

import httpx

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    MessageSendParams,
    SendMessageRequest,
    SendMessageResponse,
    SendMessageSuccessResponse,
    Task,
)
from google.adk import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools.tool_context import ToolContext

logger = logging.getLogger(__name__)


class ImageMasterAgent:
    """Image master agent that routes to specialized image agents."""

    def __init__(
        self,
        classification_agent_url: str,
        detection_agent_url: str,
        caption_agent_url: str,
    ):
        self.classification_agent_url = classification_agent_url
        self.detection_agent_url = detection_agent_url
        self.caption_agent_url = caption_agent_url
        self.classification_client: A2AClient | None = None
        self.detection_client: A2AClient | None = None
        self.caption_client: A2AClient | None = None
        self.classification_card = None
        self.detection_card = None
        self.caption_card = None

    async def initialize(self):
        """Initialize connections to sub-agents."""
        async with httpx.AsyncClient(timeout=30) as client:
            # Connect to classification agent
            try:
                cls_resolver = A2ACardResolver(
                    client, self.classification_agent_url
                )
                self.classification_card = await cls_resolver.get_agent_card()
                self.classification_client = A2AClient(
                    client, agent_card=self.classification_card
                )
                logger.info(
                    f'Connected to classification agent: {self.classification_card.name}'
                )
            except Exception as e:
                logger.error(f'Failed to connect to classification agent: {e}')

            # Connect to detection agent
            try:
                det_resolver = A2ACardResolver(client, self.detection_agent_url)
                self.detection_card = await det_resolver.get_agent_card()
                self.detection_client = A2AClient(
                    client, agent_card=self.detection_card
                )
                logger.info(
                    f'Connected to detection agent: {self.detection_card.name}'
                )
            except Exception as e:
                logger.error(f'Failed to connect to detection agent: {e}')

            # Connect to caption agent
            try:
                cap_resolver = A2ACardResolver(client, self.caption_agent_url)
                self.caption_card = await cap_resolver.get_agent_card()
                self.caption_client = A2AClient(client, agent_card=self.caption_card)
                logger.info(f'Connected to caption agent: {self.caption_card.name}')
            except Exception as e:
                logger.error(f'Failed to connect to caption agent: {e}')

    def create_agent(self) -> Agent:
        """Create the image master agent."""
        gemini_model = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash-exp')
        return Agent(
            model=gemini_model,
            name='ImageMasterAgent',
            instruction=self.root_instruction,
            before_model_callback=self.before_model_callback,
            description=(
                'Image master agent that routes image requests to classification, '
                'detection, or caption agents based on task requirements.'
            ),
            tools=[
                self.route_to_classification_agent,
                self.route_to_detection_agent,
                self.route_to_caption_agent,
            ],
        )

    def root_instruction(self, context: ReadonlyContext) -> str:
        """Generate root instruction for image master agent."""
        return f"""
        **Role:** You are an Image Master Agent responsible for routing image-based 
        requests to specialized sub-agents.

        **Core Directives:**

        * **Task Analysis:** Analyze each image request to determine the appropriate agent:
          - Classification Agent: For categorizing images, identifying image types
          - Detection Agent: For object detection, finding specific objects in images
          - Caption Agent: For generating descriptive captions, image descriptions

        * **Routing Logic:**
          - Use `route_to_classification_agent` for: image categorization, type identification
          - Use `route_to_detection_agent` for: object detection, finding objects in images
          - Use `route_to_caption_agent` for: generating descriptions, captions, summaries

        * **Multi-Agent Coordination:** If a query requires multiple agents, 
          coordinate between them and synthesize results.

        * **Transparent Communication:** Present complete responses from sub-agents to users.

        **Available Agents:**
        - Classification Agent: {self.classification_card.name if self.classification_card else "Not connected"}
        - Detection Agent: {self.detection_card.name if self.detection_card else "Not connected"}
        - Caption Agent: {self.caption_card.name if self.caption_card else "Not connected"}
        """

    def before_model_callback(
        self, callback_context: CallbackContext, llm_request
    ):
        """Initialize session state if needed."""
        state = callback_context.state
        if 'session_id' not in state:
            state['session_id'] = str(uuid.uuid4())
        if 'context_id' not in state:
            state['context_id'] = str(uuid.uuid4())

    async def route_to_classification_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to classification agent."""
        if not self.classification_client:
            raise ValueError('Classification agent not connected')
        return await self._send_to_agent(
            self.classification_client, task, tool_context
        )

    async def route_to_detection_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to detection agent."""
        if not self.detection_client:
            raise ValueError('Detection agent not connected')
        return await self._send_to_agent(self.detection_client, task, tool_context)

    async def route_to_caption_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to caption agent."""
        if not self.caption_client:
            raise ValueError('Caption agent not connected')
        return await self._send_to_agent(self.caption_client, task, tool_context)

    async def _send_to_agent(
        self, client: A2AClient, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Helper to send message to an agent."""
        state = tool_context.state
        context_id = state.get('context_id', str(uuid.uuid4()))
        task_id = state.get('task_id')

        payload = {
            'message': {
                'role': 'user',
                'parts': [{'type': 'text', 'text': task}],
                'messageId': str(uuid.uuid4()),
                'contextId': context_id,
            },
        }

        if task_id:
            payload['message']['taskId'] = task_id

        message_request = SendMessageRequest(
            id=str(uuid.uuid4()),
            params=MessageSendParams.model_validate(payload),
        )

        send_response: SendMessageResponse = await client.send_message(
            message_request=message_request
        )

        if not isinstance(send_response.root, SendMessageSuccessResponse):
            logger.error('Received non-success response')
            return None

        if not isinstance(send_response.root.result, Task):
            logger.error('Received non-task response')
            return None

        return send_response.root.result

