"""Agent executor for text master agent."""

import logging
from typing import override

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import (
    Part,
    Task,
    TaskState,
    TextPart,
    UnsupportedOperationError,
)
from a2a.utils import new_agent_text_message, new_task
from a2a.utils.errors import ServerError
from google.adk import Runner
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from .text_master_agent import TextMasterAgent

logger = logging.getLogger(__name__)


class TextMasterAgentExecutor(AgentExecutor):
    """Executor for text master agent."""

    def __init__(
        self,
        rag_agent_url: str,
        sql_agent_url: str,
        web_search_agent_url: str,
    ):
        self.text_master = TextMasterAgent(
            rag_agent_url, sql_agent_url, web_search_agent_url
        )
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the text master and agent."""
        await self.text_master.initialize()
        self.agent = self.text_master.create_agent()
        self.runner = Runner(
            app_name=self.agent.name,
            agent=self.agent,
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )

    @override
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute text master agent request."""
        if not self.agent:
            await self.initialize()

        query = context.get_user_input()
        task = context.current_task
        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.context_id)

        try:
            from google.genai import types as genai_types

            content = genai_types.Content(
                role='user', parts=[genai_types.Part.from_text(text=query)]
            )

            session_id = context.context_id
            async for event in self.runner.run_async(
                user_id='text_master_user',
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
                    await updater.add_artifact(
                        [Part(root=TextPart(text=response_text))],
                        name='response',
                    )
                    await updater.complete()
                    break
                else:
                    await updater.update_status(
                        TaskState.working,
                        new_agent_text_message(
                            'Processing text request...',
                            task.context_id,
                            task.id,
                        ),
                    )

        except Exception as e:
            logger.error(f'Error in text master execution: {e}')
            await updater.update_status(
                TaskState.failed,
                new_agent_text_message(
                    f'Error: {str(e)}',
                    task.context_id,
                    task.id,
                ),
            )
            raise ServerError(error=ValueError(f'Execution error: {e}')) from e

    @override
    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> Task | None:
        """Cancel not supported."""
        raise ServerError(error=UnsupportedOperationError())

