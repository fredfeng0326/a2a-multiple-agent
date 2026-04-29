import os

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import (Part, Task, TextPart, UnsupportedOperationError)
from a2a.utils import (completed_task, new_artifact)
from a2a.utils.errors import ServerError

from deepseek_react_agent import ReActAgent


class WeatherAgentExecutor(AgentExecutor):

    async def execute(
            self,
            context: RequestContext,
            event_queue: EventQueue,

    ) -> None:
        # 1. Retrieve the message sent by the user
        text = context.message.parts[0].root.text

        # 2. Create the agent
        agent = ReActAgent()
        try:
            # 3. Connect to the Gaode MCP service
            await agent.connect_to_streamable_http_server(
                url=f"https://mcp.amap.com/mcp?key={os.getenv('GAODE_API_KEY')}",
                headers={}
            )

            # 4. Call the agent to get the response
            response = await agent.process_query(text)

            # 5. Push the agent response into the event queue
            await event_queue.enqueue_event(
                completed_task(
                    context.task_id,
                    context.context_id,
                    [new_artifact(parts=[Part(root=TextPart(text=response))], name="天气查询结果")],
                    [context.message],
                )
            )
        finally:
            await agent.cleanup()

    async def cancel(
            self, request: RequestContext, event_queue: EventQueue
    ) -> Task | None:
        raise ServerError(error=UnsupportedOperationError())
