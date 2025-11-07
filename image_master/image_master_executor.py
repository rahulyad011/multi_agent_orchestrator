"""Agent executor for image master agent."""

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
from .image_master_agent import ImageMasterAgent

logger = logging.getLogger(__name__)


class ImageMasterAgentExecutor(AgentExecutor):
    """Executor for image master agent."""

    def __init__(
        self,
        classification_agent_url: str,
        detection_agent_url: str,
        caption_agent_url: str,
    ):
        self.image_master = ImageMasterAgent(
            classification_agent_url, detection_agent_url, caption_agent_url
        )
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the image master and agent."""
        await self.image_master.initialize()
        self.agent = self.image_master.create_agent()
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
        """Execute image master agent request."""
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

            # Extract image parts
            content_parts = [genai_types.Part.from_text(text=query)]
            if context.message and context.message.parts:
                for part in context.message.parts:
                    if hasattr(part, 'file') and part.file:
                        from PIL import Image
                        from io import BytesIO
                        import base64

                        # FileWithBytes stores bytes as base64-encoded string
                        file_bytes = part.file.bytes
                        if isinstance(file_bytes, str):
                            # Decode base64 string to bytes
                            file_bytes = base64.b64decode(file_bytes)
                        
                        img = Image.open(BytesIO(file_bytes))
                        content_parts.append(genai_types.Part.from_image(image=img))

            content = genai_types.Content(role='user', parts=content_parts)

            session_id = context.context_id
            async for event in self.runner.run_async(
                user_id='image_master_user',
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
                            'Processing image request...',
                            task.context_id,
                            task.id,
                        ),
                    )

        except Exception as e:
            logger.error(f'Error in image master execution: {e}')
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

