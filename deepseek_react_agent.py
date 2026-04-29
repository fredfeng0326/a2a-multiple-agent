import json
import os
from typing import Optional

import dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from openai import OpenAI

# Load environment variables
dotenv.load_dotenv()


class ReActAgent:
    """ReAct agent."""

    def __init__(self):
        """Initialize the ReAct agent."""
        self.session: Optional[ClientSession] = None
        self.openai = OpenAI(
            base_url="https://api.deepseek.com/v1",
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )
        self.messages = [{
            "role": "system",
            "content": "你是一个乐于助人的AI助手。你可以调用工具来获取实时信息。请优先使用工具回答问题。回答问题尽可能简洁，不要长篇大论，如果不知道或者无法回答请直接告诉用户。"
        }]

    async def connect_to_streamable_http_server(self, url: str, headers: Optional[dict] = None):
        """Connect to a streamable HTTP MCP server."""
        print("Initializing MCP server")
        self._streams_context = streamablehttp_client(url=url, headers=headers)
        read_stream, write_stream, _ = await self._streams_context.__aenter__()

        self._session_context = ClientSession(read_stream, write_stream)
        self.session: ClientSession = await self._session_context.__aenter__()

        # Initialize session
        await self.session.initialize()
        print("MCP server initialization completed")
        print("Available MCP tools:")
        response = await self.session.list_tools()
        for tool in response.tools:
            print(f"Tool[{tool.name}]: {tool.description}")

    async def process_query(self, query: str) -> str:
        """Process user input with DeepSeek and MCP tools."""
        # Fetch MCP tools and assemble the available tool list
        response = await self.session.list_tools()
        available_tools = [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema,
                }
            }
            for tool in response.tools
        ]

        # Append user message
        self.messages.append({"role": "user", "content": query})

        # Call the DeepSeek model for a response
        response = self.openai.chat.completions.create(
            model="deepseek-chat",
            messages=self.messages,
            tools=available_tools,
        )

        # Extract model response and potential tool calls
        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        # Check whether the model wants to call tools
        if tool_calls:
            # Add model response to conversation history
            self.messages.append(response_message.model_dump())

            # Execute tool calls
            for tool_call in tool_calls:
                print("Calling MCP tool: ", tool_call.function.name)
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                # Call MCP server to execute the tool
                result = await self.session.call_tool(tool_name, tool_args)
                print(f"Tool[{tool_call.function.name}] result: {result.model_dump()}")
                # Append tool result to conversation history
                self.messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": tool_name,
                    "content": json.dumps(result.model_dump()),
                })

            # Call the model again to generate final reply from tool outputs (without tool list)
            second_response = self.openai.chat.completions.create(
                model="deepseek-chat",
                messages=self.messages,
            )

            # Append final message and return
            self.messages.append(second_response.choices[0].message.model_dump())
            return "Assistant: " + second_response.choices[0].message.content
        else:
            # Return directly if no tool call is needed
            self.messages.append(response_message.model_dump())
            return "Assistant: " + response_message.content

    async def chat_loop(self):
        """Run a multi-turn chat loop."""
        while True:
            try:
                # Read user input; exit when user types quit
                query = input("\nQuery: ").strip()
                if query.lower() == "quit":
                    break
                # Call process_query and print the response
                response = await self.process_query(query)
                print(response)
            except Exception as e:
                print(f"\nError: {str(e)}")

    async def cleanup(self):
        """Clean up session and streaming context."""
        if self._session_context:
            await self._session_context.__aexit__(None, None, None)
        if self._streams_context:
            await self._streams_context.__aexit__(None, None, None)
