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
        try:
            tools = await MCPToolset(
                connection_params=SseServerParams(url=self.mcp_server_url)
            ).get_tools()

            logger.info(f'Loaded {len(tools)} MCP tools for RAG agent')
            for tool in tools:
                logger.info(f'  - {tool.name}')
        except Exception as e:
            logger.warning(f'Failed to load MCP tools from {self.mcp_server_url}: {e}')
            logger.warning('RAG agent will work without MCP tools, but document retrieval will be limited.')
            tools = []  # Continue without tools

        generate_content_config = genai_types.GenerateContentConfig(
            temperature=0.0
        )
        model = os.getenv('LITELLM_MODEL', 'gemini/gemini-2.0-flash-exp')

        # Adjust instructions based on whether we have MCP tools
        if tools:
            instruction = """
            You are a RAG (Retrieval-Augmented Generation) Agent specialized in 
            document retrieval and knowledge base queries. You use MCP tools to 
            search and retrieve information from document stores and knowledge bases.
            
            When given a query:
            1. Use available MCP tools to search for relevant documents
            2. Retrieve and analyze the retrieved information
            3. Provide comprehensive answers based on the retrieved context
            4. Cite sources when possible
            
            Always use the MCP tools available to you for document retrieval.
            """
        else:
            instruction = """
            You are a RAG (Retrieval-Augmented Generation) Agent. 
            
            NOTE: MCP tools for document retrieval are currently not available.
            When answering queries, provide helpful information based on your training data,
            but acknowledge that you cannot access external document stores at this time.
            
            Start your responses with: "Note: Document retrieval tools are not available. 
            Based on general knowledge: " and then provide your answer.
            """
        
        self.agent = Agent(
            name='RAGAgent',
            instruction=instruction,
            model=LiteLlm(model=model),
            generate_content_config=generate_content_config,
            tools=tools if tools else [],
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

            accumulated_text = ''
            seen_status = False

            async for event in self.runner.run_async(
                user_id='rag_user', session_id=session_id, new_message=content
            ):
                # Check if event has content parts with text
                if hasattr(event, 'content') and event.content:
                    if hasattr(event.content, 'parts'):
                        for part in event.content.parts:
                            if hasattr(part, 'text') and part.text:
                                # Stream text chunks as they come
                                chunk_text = part.text
                                if chunk_text:
                                    accumulated_text += chunk_text
                                    yield {
                                        'is_task_complete': False,
                                        'content': chunk_text,
                                    }

                # Check for tool calls or intermediate status
                if not event.is_final_response() and not seen_status:
                    # Show status when searching/processing
                    if hasattr(event, 'tool_calls') or hasattr(event, 'function_calls'):
                        yield {
                            'is_task_complete': False,
                            'content': '\n[Searching documents and retrieving relevant chunks...]\n',
                        }
                        seen_status = True

                # Final response
                if event.is_final_response():
                    # Yield any remaining text
                    if accumulated_text:
                        # Final chunk if there's any remaining content
                        final_text = '\n'.join(
                            [
                                p.text
                                for p in event.content.parts
                                if hasattr(p, 'text') and p.text
                            ]
                        )
                        if final_text and final_text not in accumulated_text:
                            yield {
                                'is_task_complete': False,
                                'content': final_text,
                            }
                    
                    yield {
                        'is_task_complete': True,
                        'content': '',
                    }
                    break

        except Exception as e:
            logger.error(f'Error in RAG agent: {e}', exc_info=True)
            error_msg = f'Error processing query: {str(e)}'
            if 'Connection' in str(e) or 'refused' in str(e).lower():
                error_msg += '\n\nNote: MCP server may not be running. Please ensure the MCP server is available at the configured URL.'
            yield {
                'is_task_complete': True,
                'content': error_msg,
            }

