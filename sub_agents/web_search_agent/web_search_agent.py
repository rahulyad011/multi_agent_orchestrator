"""Web Search Agent with MCP tools."""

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


class WebSearchAgent:
    """Web Search Agent with MCP tools."""

    SUPPORTED_CONTENT_TYPES = ['text', 'text/plain']

    def __init__(self, mcp_server_url: str = 'http://localhost:10100/sse'):
        self.mcp_server_url = mcp_server_url
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the Web Search agent with MCP tools."""
        # Get MCP tools
        tools = await MCPToolset(
            connection_params=SseServerParams(url=self.mcp_server_url)
        ).get_tools()

        logger.info(f'Loaded {len(tools)} MCP tools for Web Search agent')
        for tool in tools:
            logger.info(f'  - {tool.name}')

        generate_content_config = genai_types.GenerateContentConfig(
            temperature=0.0
        )
        model = os.getenv('LITELLM_MODEL', 'gemini/gemini-2.0-flash-exp')

        self.agent = Agent(
            name='WebSearchAgent',
            instruction="""
            You are a Web Search Agent specialized in searching the web for 
            current information. You use MCP tools to perform web searches and 
            retrieve real-time information.
            
            When given a query:
            1. Use MCP tools to search the web for relevant information
            2. Retrieve and analyze search results
            3. Synthesize information from multiple sources
            4. Provide comprehensive answers with citations when possible
            
            Always use web search tools to get the most current information.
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
        """Stream response from Web Search agent."""
        if not self.agent:
            await self.initialize()

        try:
            from google.genai import types as genai_types

            content = genai_types.Content(
                role='user', parts=[genai_types.Part.from_text(text=query)]
            )

            async for event in self.runner.run_async(
                user_id='web_search_user',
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
                        'content': 'Searching the web...',
                    }

        except Exception as e:
            logger.error(f'Error in Web Search agent: {e}')
            yield {
                'is_task_complete': True,
                'require_user_input': False,
                'content': f'Error: {str(e)}',
            }

