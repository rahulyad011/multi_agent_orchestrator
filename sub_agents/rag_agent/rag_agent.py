"""RAG Agent with MCP tools for document retrieval."""

import logging
import os
from collections.abc import AsyncIterable
from typing import Any

from google.adk import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from google.adk.tools.mcp_tool.mcp_session_manager import SseServerParams
from google.genai import types as genai_types

logger = logging.getLogger(__name__)


class RAGAgent:
    """RAG Agent with MCP tools for document retrieval."""

    SUPPORTED_CONTENT_TYPES = ['text', 'text/plain']

    def __init__(self, mcp_server_url: str = 'http://localhost:10100/sse'):
        self.mcp_server_url = mcp_server_url
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the RAG agent with MCP tools."""
        # Get MCP tools
        tools = await MCPToolset(
            connection_params=SseServerParams(url=self.mcp_server_url)
        ).get_tools()

        logger.info(f'Loaded {len(tools)} MCP tools for RAG agent')
        for tool in tools:
            logger.info(f'  - {tool.name}')

        generate_content_config = genai_types.GenerateContentConfig(
            temperature=0.0
        )
        model = os.getenv('LITELLM_MODEL', 'gemini/gemini-2.0-flash-exp')

        self.agent = Agent(
            name='RAGAgent',
            instruction="""
            You are a RAG (Retrieval-Augmented Generation) Agent specialized in 
            document retrieval and knowledge base queries. You use MCP tools to 
            search and retrieve information from document stores and knowledge bases.
            
            When given a query:
            1. Use available MCP tools to search for relevant documents
            2. Retrieve and analyze the retrieved information
            3. Provide comprehensive answers based on the retrieved context
            4. Cite sources when possible
            
            Always use the MCP tools available to you for document retrieval.
            """,
            model=LiteLlm(model=model),
            generate_content_config=generate_content_config,
            tools=tools,
            disallow_transfer_to_parent=True,
            disallow_transfer_to_peers=True,
        )

        from google.adk import Runner
        from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
        from google.adk.sessions.in_memory_session_service import InMemorySessionService

        self.runner = Runner(
            app_name=self.agent.name,
            agent=self.agent,
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )

    async def stream(
        self, query: str, session_id: str
    ) -> AsyncIterable[dict[str, Any]]:
        """Stream response from RAG agent."""
        if not self.agent:
            await self.initialize()

        try:
            from google.genai import types as genai_types

            content = genai_types.Content(
                role='user', parts=[genai_types.Part.from_text(text=query)]
            )

            async for event in self.runner.run_async(
                user_id='rag_user', session_id=session_id, new_message=content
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
                        'content': 'Searching documents...',
                    }

        except Exception as e:
            logger.error(f'Error in RAG agent: {e}')
            yield {
                'is_task_complete': True,
                'require_user_input': False,
                'content': f'Error: {str(e)}',
            }

