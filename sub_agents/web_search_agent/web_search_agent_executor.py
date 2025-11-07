"""Agent executor for Web Search agent."""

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
from .web_search_agent import WebSearchAgent

logger = logging.getLogger(__name__)


class WebSearchAgentExecutor(AgentExecutor):
    """Executor for Web Search agent."""

    def __init__(self, mcp_server_url: str = 'http://localhost:10100/sse'):
        self.agent = WebSearchAgent(mcp_server_url=mcp_server_url)

    @override
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute Web Search agent request."""
        query = context.get_user_input()
        task = context.current_task
        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.context_id)

        try:
            async for item in self.agent.stream(query, task.context_id):
                if item['is_task_complete']:
                    await updater.add_artifact(
                        [Part(root=TextPart(text=item['content']))],
                        name='response',
                    )
                    await updater.complete()
                    break
                else:
                    await updater.update_status(
                        TaskState.working,
                        new_agent_text_message(
                            item['content'],
                            task.context_id,
                            task.id,
                        ),
                    )

        except Exception as e:
            logger.error(f'Error in Web Search agent execution: {e}')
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

