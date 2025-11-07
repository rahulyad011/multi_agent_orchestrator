"""Agent executor for image classification agent."""

import logging
from io import BytesIO
from typing import override

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import (
    FilePart,
    Part,
    Task,
    TaskState,
    TextPart,
    UnsupportedOperationError,
)
from a2a.utils import new_agent_text_message, new_task
from a2a.utils.errors import ServerError
from .image_classification_agent import ImageClassificationAgent

logger = logging.getLogger(__name__)


class ImageClassificationAgentExecutor(AgentExecutor):
    """Executor for image classification agent."""

    def __init__(self):
        self.agent = ImageClassificationAgent()

    @override
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute image classification agent request."""
        query = context.get_user_input() or 'Classify this image'
        task = context.current_task
        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.context_id)

        # Extract image from message
        image_bytes = None
        if context.message and context.message.parts:
            for part in context.message.parts:
                if hasattr(part, 'file') and part.file:
                    if hasattr(part.file, 'bytes'):
                        import base64
                        # FileWithBytes stores bytes as base64-encoded string
                        file_bytes = part.file.bytes
                        if isinstance(file_bytes, str):
                            # Decode base64 string to bytes
                            image_bytes = base64.b64decode(file_bytes)
                        else:
                            image_bytes = file_bytes
                    break

        try:
            async for item in self.agent.stream(query, task.context_id, image_bytes):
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
            logger.error(f'Error in image classification agent execution: {e}')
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

