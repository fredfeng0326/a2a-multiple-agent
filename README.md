# Weather Agent

This project is an **A2A-based agent** built for a **multi-agent framework**, with the model layer powered by **OpenAI-compatible APIs** (currently using DeepSeek through the OpenAI SDK interface).

It is designed to be **extensible**, and currently provides a practical weather-domain capability: querying weather information via the **Gaode (Amap) API** through an MCP service.

## Features

- Built on the A2A agent protocol and server runtime.
- Uses an OpenAI-compatible chat-completions interface for tool-augmented reasoning.
- Integrates with Gaode Map services for:
  - weather forecast queries
  - air quality report queries
- Supports tool-calling workflows via MCP.
- Clear extension points for adding more tools and domain skills.

## Architecture Overview

- `__main__.py`
  - Defines `AgentCard`, capabilities, and skills.
  - Boots the A2A HTTP server with `uvicorn`.
- `agent_executor.py`
  - Implements request execution flow for the Weather agent.
  - Receives user messages, invokes the agent, and returns task artifacts.
- `deepseek_react_agent.py`
  - Implements a ReAct-style tool-calling loop.
  - Connects to MCP server and executes available tools.
  - Uses OpenAI SDK-compatible API to produce final responses.

## Extensibility

You can extend this agent in multiple ways:

- Add new `AgentSkill` entries in `__main__.py` to expose new capabilities.
- Connect additional MCP servers in `deepseek_react_agent.py`.
- Add custom tool-selection policies or response post-processing.
- Replace the current model endpoint while keeping the OpenAI-compatible interface.

## Prerequisites

- Python 3.12+
- A valid API key for the model provider
- A valid Gaode API key

## Environment Variables

Set the following variables in your environment (or `.env`):

- `DEEPSEEK_API_KEY`: model API key used by the OpenAI SDK-compatible client
- `GAODE_API_KEY`: key used to access Gaode Map MCP endpoint
