"""Agent executor for orchestrator agent."""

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
from .orchestrator_agent import OrchestratorAgent

logger = logging.getLogger(__name__)


class OrchestratorAgentExecutor(AgentExecutor):
    """Executor for orchestrator agent."""

    def __init__(self, text_agent_url: str, image_agent_url: str):
        self.orchestrator = OrchestratorAgent(text_agent_url, image_agent_url)
        self.agent = None
        self.runner = None

    async def initialize(self):
        """Initialize the orchestrator and agent."""
        await self.orchestrator.initialize()
        self.agent = self.orchestrator.create_agent()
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
        """Execute orchestrator agent request."""
        logger.info('Orchestrator execute called')
        if not self.agent:
            await self.initialize()

        query = context.get_user_input()
        logger.info(f'User input: {query}')
        task = context.current_task
        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.context_id)

        try:
            # Extract image parts if present
            image_parts = []
            if context.message and context.message.parts:
                for part in context.message.parts:
                    if hasattr(part, 'file') and part.file:
                        image_parts.append(part)

            # Create content for ADK agent
            from google.genai import types as genai_types

            content_parts = [genai_types.Part.from_text(text=query)]
            for img_part in image_parts:
                if hasattr(img_part, 'file') and hasattr(img_part.file, 'bytes'):
                    # Convert to PIL Image for ADK
                    from PIL import Image
                    from io import BytesIO
                    import base64

                    # FileWithBytes stores bytes as base64-encoded string
                    file_bytes = img_part.file.bytes
                    if isinstance(file_bytes, str):
                        # Decode base64 string to bytes
                        file_bytes = base64.b64decode(file_bytes)
                    
                    img = Image.open(BytesIO(file_bytes))
                    content_parts.append(genai_types.Part.from_image(image=img))

            content = genai_types.Content(role='user', parts=content_parts)

            # Run the agent
            session_id = context.context_id
            async for event in self.runner.run_async(
                user_id='orchestrator_user',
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
                    # Send intermediate updates
                    await updater.update_status(
                        TaskState.working,
                        new_agent_text_message(
                            'Processing request...',
                            task.context_id,
                            task.id,
                        ),
                    )

        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            logger.error(f'Error in orchestrator execution: {e}')
            logger.error(f'Traceback: {error_traceback}')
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

