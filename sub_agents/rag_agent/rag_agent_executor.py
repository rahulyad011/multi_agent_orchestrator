"""Agent executor for RAG agent."""

import logging
from typing import override

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import (
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)
from a2a.utils import new_text_artifact
from a2a.utils.errors import ServerError
from .rag_agent import RAGAgent

logger = logging.getLogger(__name__)


class RAGAgentExecutor(AgentExecutor):
    """Executor for RAG agent."""

    def __init__(self, mcp_server_url: str = 'http://localhost:10100/sse'):
        self.agent = RAGAgent(mcp_server_url=mcp_server_url)

    @override
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute RAG agent request."""
        query = context.get_user_input()
        if not context.message:
            raise Exception('No message provided')

        try:
            async for event in self.agent.stream(query, context.context_id):
                message = TaskArtifactUpdateEvent(
                    context_id=context.context_id,  # type: ignore
                    task_id=context.task_id,  # type: ignore
                    artifact=new_text_artifact(
                        name='current_result',
                        text=event['content'],
                    ),
                )
                await event_queue.enqueue_event(message)
                if event['is_task_complete']:
                    break

            status = TaskStatusUpdateEvent(
                context_id=context.context_id,  # type: ignore
                task_id=context.task_id,  # type: ignore
                status=TaskStatus(state=TaskState.completed),
                final=True,
            )
            await event_queue.enqueue_event(status)

        except Exception as e:
            logger.error(f'Error in RAG agent execution: {e}')
            status = TaskStatusUpdateEvent(
                context_id=context.context_id,  # type: ignore
                task_id=context.task_id,  # type: ignore
                status=TaskStatus(state=TaskState.failed),
                final=True,
            )
            await event_queue.enqueue_event(status)
            raise ServerError(error=ValueError(f'Execution error: {e}')) from e

    @override
    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        """Cancel not supported."""
        raise Exception('cancel not supported')

