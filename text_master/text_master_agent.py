"""Text master agent that routes to RAG, SQL, and Web Search agents."""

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


class TextMasterAgent:
    """Text master agent that routes to specialized text agents."""

    def __init__(
        self,
        rag_agent_url: str,
        sql_agent_url: str,
        web_search_agent_url: str,
    ):
        self.rag_agent_url = rag_agent_url
        self.sql_agent_url = sql_agent_url
        self.web_search_agent_url = web_search_agent_url
        self.rag_client: A2AClient | None = None
        self.sql_client: A2AClient | None = None
        self.web_search_client: A2AClient | None = None
        self.rag_card = None
        self.sql_card = None
        self.web_search_card = None

    async def initialize(self):
        """Initialize connections to sub-agents."""
        async with httpx.AsyncClient(timeout=30) as client:
            # Connect to RAG agent
            try:
                rag_resolver = A2ACardResolver(client, self.rag_agent_url)
                self.rag_card = await rag_resolver.get_agent_card()
                self.rag_client = A2AClient(client, agent_card=self.rag_card)
                logger.info(f'Connected to RAG agent: {self.rag_card.name}')
            except Exception as e:
                logger.error(f'Failed to connect to RAG agent: {e}')

            # Connect to SQL agent
            try:
                sql_resolver = A2ACardResolver(client, self.sql_agent_url)
                self.sql_card = await sql_resolver.get_agent_card()
                self.sql_client = A2AClient(client, agent_card=self.sql_card)
                logger.info(f'Connected to SQL agent: {self.sql_card.name}')
            except Exception as e:
                logger.error(f'Failed to connect to SQL agent: {e}')

            # Connect to Web Search agent
            try:
                web_resolver = A2ACardResolver(client, self.web_search_agent_url)
                self.web_search_card = await web_resolver.get_agent_card()
                self.web_search_client = A2AClient(
                    client, agent_card=self.web_search_card
                )
                logger.info(
                    f'Connected to Web Search agent: {self.web_search_card.name}'
                )
            except Exception as e:
                logger.error(f'Failed to connect to Web Search agent: {e}')

    def create_agent(self) -> Agent:
        """Create the text master agent."""
        gemini_model = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash-exp')
        return Agent(
            model=gemini_model,
            name='TextMasterAgent',
            instruction=self.root_instruction,
            before_model_callback=self.before_model_callback,
            description=(
                'Text master agent that routes requests to RAG, SQL, '
                'or Web Search agents based on query type.'
            ),
            tools=[
                self.route_to_rag_agent,
                self.route_to_sql_agent,
                self.route_to_web_search_agent,
            ],
        )

    def root_instruction(self, context: ReadonlyContext) -> str:
        """Generate root instruction for text master agent."""
        return f"""
        **Role:** You are a Text Master Agent responsible for routing text-based queries 
        to specialized sub-agents.

        **Core Directives:**

        * **Query Analysis:** Analyze each query to determine the appropriate agent:
          - RAG Agent: For document retrieval, knowledge base queries, contextual information
          - SQL Agent: For database queries, data extraction, structured data questions
          - Web Search Agent: For real-time information, current events, web searches

        * **Routing Logic:**
          - Use `route_to_rag_agent` for: document search, knowledge base queries, 
            retrieving stored information
          - Use `route_to_sql_agent` for: database queries, SQL generation, data analysis
          - Use `route_to_web_search_agent` for: current information, web searches, 
            real-time data

        * **Multi-Agent Coordination:** If a query requires multiple agents, 
          coordinate between them and synthesize results.

        * **Transparent Communication:** Present complete responses from sub-agents to users.

        **Available Agents:**
        - RAG Agent: {self.rag_card.name if self.rag_card else "Not connected"}
        - SQL Agent: {self.sql_card.name if self.sql_card else "Not connected"}
        - Web Search Agent: {self.web_search_card.name if self.web_search_card else "Not connected"}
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

    async def route_to_rag_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to RAG agent."""
        if not self.rag_client:
            raise ValueError('RAG agent not connected')
        return await self._send_to_agent(self.rag_client, task, tool_context)

    async def route_to_sql_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to SQL agent."""
        if not self.sql_client:
            raise ValueError('SQL agent not connected')
        return await self._send_to_agent(self.sql_client, task, tool_context)

    async def route_to_web_search_agent(
        self, task: str, tool_context: ToolContext
    ) -> Task | None:
        """Route request to Web Search agent."""
        if not self.web_search_client:
            raise ValueError('Web Search agent not connected')
        return await self._send_to_agent(self.web_search_client, task, tool_context)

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

