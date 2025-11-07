"""Orchestrator agent that routes requests to text or image master agents."""

import asyncio
import logging
import os
import uuid
from typing import Any

import httpx

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    Message,
    MessageSendParams,
    Part,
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


class OrchestratorAgent:
    """Orchestrator agent that routes to text or image master agents."""

    def __init__(self, text_agent_url: str, image_agent_url: str):
        self.text_agent_url = text_agent_url
        self.image_agent_url = image_agent_url
        self.text_client: A2AClient | None = None
        self.image_client: A2AClient | None = None
        self.text_card = None
        self.image_card = None

    async def initialize(self):
        """Initialize connections to master agents."""
        async with httpx.AsyncClient(timeout=30) as client:
            # Connect to text master agent
            try:
                text_resolver = A2ACardResolver(client, self.text_agent_url)
                self.text_card = await text_resolver.get_agent_card()
                self.text_client = A2AClient(client, agent_card=self.text_card)
                logger.info(f'Connected to text agent: {self.text_card.name}')
            except Exception as e:
                logger.error(f'Failed to connect to text agent: {e}')

            # Connect to image master agent
            try:
                image_resolver = A2ACardResolver(client, self.image_agent_url)
                self.image_card = await image_resolver.get_agent_card()
                self.image_client = A2AClient(client, agent_card=self.image_card)
                logger.info(f'Connected to image agent: {self.image_card.name}')
            except Exception as e:
                logger.error(f'Failed to connect to image agent: {e}')

    def create_agent(self) -> Agent:
        """Create the orchestrator agent."""
        gemini_model = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash-exp')
        return Agent(
            model=gemini_model,
            name='OrchestratorAgent',
            instruction=self.root_instruction,
            before_model_callback=self.before_model_callback,
            description=(
                'Orchestrator agent that routes user requests to appropriate '
                'text or image processing agents based on input type and content.'
            ),
            tools=[self.route_to_text_agent, self.route_to_image_agent],
        )

    def root_instruction(self, context: ReadonlyContext) -> str:
        """Generate root instruction for orchestrator."""
        return f"""
        **Role:** You are an expert Orchestrator Agent responsible for routing user requests 
        to the appropriate specialized agent system.

        **Core Directives:**

        * **Request Analysis:** Analyze each user request to determine if it requires:
          - Text-based processing (questions, queries, data analysis, web search, SQL queries, RAG)
          - Image-based processing (image analysis, classification, object detection, captioning)

        * **Routing Logic:**
          - If the request contains text questions, queries, or data-related tasks → use `route_to_text_agent`
          - If the request contains images or image-related tasks → use `route_to_image_agent`
          - If the request contains both text and images, prioritize based on the primary intent

        * **Agent Delegation:** 
          - Use `route_to_text_agent` for: questions, web searches, SQL queries, document retrieval (RAG)
          - Use `route_to_image_agent` for: image classification, object detection, image captioning

        * **Transparent Communication:** Always present the complete response from the routed agent to the user.

        * **Context Preservation:** Include all relevant context when routing to agents.

        **Available Agents:**
        - Text Master Agent: {self.text_card.name if self.text_card else "Not connected"}
        - Image Master Agent: {self.image_card.name if self.image_card else "Not connected"}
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

    async def route_to_text_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to text master agent."""
        if not self.text_client:
            raise ValueError('Text agent not connected')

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

        send_response: SendMessageResponse = await self.text_client.send_message(
            message_request=message_request
        )

        if not isinstance(send_response.root, SendMessageSuccessResponse):
            logger.error('Received non-success response from text agent')
            return None

        if not isinstance(send_response.root.result, Task):
            logger.error('Received non-task response from text agent')
            return None

        return send_response.root.result

    async def route_to_image_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to image master agent."""
        if not self.image_client:
            raise ValueError('Image agent not connected')

        state = tool_context.state
        context_id = state.get('context_id', str(uuid.uuid4()))
        task_id = state.get('task_id')

        # Extract image parts from context if available
        parts = [{'type': 'text', 'text': task}]
        
        # Check if there are image parts in the original message
        # This would need to be passed through the context
        # For now, we'll just send the text task

        payload = {
            'message': {
                'role': 'user',
                'parts': parts,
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

        send_response: SendMessageResponse = await self.image_client.send_message(
            message_request=message_request
        )

        if not isinstance(send_response.root, SendMessageSuccessResponse):
            logger.error('Received non-success response from image agent')
            return None

        if not isinstance(send_response.root.result, Task):
            logger.error('Received non-task response from image agent')
            return None

        return send_response.root.result

