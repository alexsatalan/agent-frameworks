# from contextlib import AsyncExitStack
# from .accounts_client import read_accounts_resource, read_strategy_resource
# from .tracers import make_trace_id
# from agents import Agent, Tool, Runner, OpenAIChatCompletionsModel, trace
# from openai import AsyncOpenAI
# from dotenv import load_dotenv
# import os
# import json
# from .templates import (
#     researcher_instructions,
#     trader_instructions,
#     trade_message,
#     rebalance_message,
#     research_tool,
# )
# from .mcp_servers import trader_mcp_toolsets, researcher_mcp_toolsets

# load_dotenv(override=True)

# deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
# google_api_key = os.getenv("GOOGLE_API_KEY")
# grok_api_key = os.getenv("GROK_API_KEY")
# openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

# DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
# GROK_BASE_URL = "https://api.x.ai/v1"
# GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
# OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# MAX_TURNS = 30

# openrouter_client = AsyncOpenAI(base_url=OPENROUTER_BASE_URL, api_key=openrouter_api_key)
# deepseek_client = AsyncOpenAI(base_url=DEEPSEEK_BASE_URL, api_key=deepseek_api_key)
# grok_client = AsyncOpenAI(base_url=GROK_BASE_URL, api_key=grok_api_key)
# gemini_client = AsyncOpenAI(base_url=GEMINI_BASE_URL, api_key=google_api_key)


# def get_model(model_name: str):
#     if "/" in model_name:
#         return OpenAIChatCompletionsModel(model=model_name, openai_client=openrouter_client)
#     elif "deepseek" in model_name:
#         return OpenAIChatCompletionsModel(model=model_name, openai_client=deepseek_client)
#     elif "grok" in model_name:
#         return OpenAIChatCompletionsModel(model=model_name, openai_client=grok_client)
#     elif "gemini" in model_name:
#         return OpenAIChatCompletionsModel(model=model_name, openai_client=gemini_client)
#     else:
#         return model_name


# async def get_researcher(mcp_servers, model_name) -> Agent:
#     researcher = Agent(
#         name="Researcher",
#         instructions=researcher_instructions(),
#         model=get_model(model_name),
#         tools=mcp_toolsets
#     )
#     return researcher


# async def get_researcher_tool(mcp_servers, model_name) -> Tool:
#     researcher = await get_researcher(mcp_servers, model_name)
#     return researcher.as_tool(tool_name="Researcher", tool_description=research_tool())


# class Trader:
#     def __init__(self, name: str, lastname="Trader", model_name="gpt-5.4-mini"):
#         self.name = name
#         self.lastname = lastname
#         self.agent = None
#         self.model_name = model_name
#         self.do_trade = True

#     async def create_agent(self, trader_mcp_servers, researcher_mcp_servers) -> Agent:
#         tool = await get_researcher_tool(researcher_mcp_servers, self.model_name)
#         self.agent = Agent(
#             name=self.name,
#             instructions=trader_instructions(self.name),
#             model=get_model(self.model_name),
#             tools=[tool],
#             mcp_servers=trader_mcp_servers,
#         )
#         return self.agent

#     async def get_account_report(self) -> str:
#         account = await read_accounts_resource(self.name)
#         account_json = json.loads(account)
#         account_json.pop("portfolio_value_time_series", None)
#         return json.dumps(account_json)

#     async def run_agent(self, trader_mcp_servers, researcher_mcp_servers):
#         self.agent = await self.create_agent(trader_mcp_servers, researcher_mcp_servers)
#         account = await self.get_account_report()
#         strategy = await read_strategy_resource(self.name)
#         message = (
#             trade_message(self.name, strategy, account)
#             if self.do_trade
#             else rebalance_message(self.name, strategy, account)
#         )
#         await Runner.run(self.agent, message, max_turns=MAX_TURNS)

#     async def run_with_mcp_servers(self):
#         async with AsyncExitStack() as stack:
#             trader_servers = [
#                 await stack.enter_async_context(server) for server in trader_mcp_servers()
#             ]
#             researcher_servers = [
#                 await stack.enter_async_context(server)
#                 for server in researcher_mcp_servers(self.name)
#             ]
#             await self.run_agent(trader_servers, researcher_servers)

#     async def run_with_trace(self):
#         trace_name = f"{self.name}-trading" if self.do_trade else f"{self.name}-rebalancing"
#         trace_id = make_trace_id(f"{self.name.lower()}")
#         with trace(trace_name, trace_id=trace_id):
#             await self.run_with_mcp_servers()

#     async def run(self):
#         try:
#             await self.run_with_trace()
#         except Exception as e:
#             print(f"Error running trader {self.name}: {e}")
#         self.do_trade = not self.do_trade


from __future__ import annotations

import json
import os
from typing import Sequence

from dotenv import load_dotenv

from google.adk.apps import App
from google.adk.agents import LlmAgent
from google.adk.agents.run_config import RunConfig
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.genai import types
from .tracers import LogTracer

from .accounts_client import (
    read_accounts_resource,
    read_strategy_resource,
)
from .mcp_servers import (
    researcher_mcp_toolsets,
    trader_mcp_toolsets,
)
from .templates import (
    rebalance_message,
    research_tool,
    researcher_instructions,
    trader_instructions,
    trade_message,
)


load_dotenv(override=True)


MAX_LLM_CALLS = 30

GEMINI_CONFIG = types.GenerateContentConfig(
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            initial_delay=2,
            attempts=4,
        )
    )
)

def get_model(model_name: str):
    """Resolve a model name into an ADK-compatible model.

    Gemini models can be passed directly to ADK.

    Other providers are routed through LiteLLM using its provider/model
    naming convention.
    """

    normalized = model_name.strip()

    # Native ADK Gemini integration
    if normalized.startswith("gemini"):
        return normalized

    # Already contains an explicit LiteLLM provider prefix:
    # openrouter/..., deepseek/..., xai/..., openai/..., etc.
    if "/" in normalized:
        return LiteLlm(model=normalized)

    if normalized.startswith("deepseek"):
        return LiteLlm(
            model=f"deepseek/{normalized}",
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )

    if normalized.startswith(("grok", "xai")):
        return LiteLlm(
            model=f"xai/{normalized}",
            api_key=os.getenv("GROK_API_KEY"),
        )

    # Default non-Gemini models to OpenAI.
    return LiteLlm(
        model=f"openai/{normalized}",
        api_key=os.getenv("OPENAI_API_KEY"),
    )


def get_researcher(
    mcp_toolsets: Sequence[McpToolset],
    model_name: str,
) -> LlmAgent:
    """Create the research specialist."""

    return LlmAgent(
        name="Researcher",
        description=research_tool(),
        instruction=researcher_instructions(),
        generate_content_config=GEMINI_CONFIG,
        model=get_model(model_name),
        tools=list(mcp_toolsets),
    )


def get_researcher_tool(
    mcp_toolsets: Sequence[McpToolset],
    model_name: str,
) -> AgentTool:
    """Expose the Researcher agent as a tool for the Trader."""

    researcher = get_researcher(
        mcp_toolsets=mcp_toolsets,
        model_name=model_name,
    )

    return AgentTool(agent=researcher)


class Trader:
    def __init__(
        self,
        name: str,
        lastname: str = "Trader",
        model_name: str = "gemini-2.5-flash",
    ) -> None:
        self.name = name
        self.lastname = lastname
        self.model_name = model_name

        self.agent: LlmAgent | None = None
        self.do_trade = True

    def create_agent(
        self,
        trader_toolsets: Sequence[McpToolset],
        researcher_toolsets: Sequence[McpToolset],
    ) -> LlmAgent:
        """Create the Trader with its MCP tools and Researcher tool."""

        researcher_tool = get_researcher_tool(
            mcp_toolsets=researcher_toolsets,
            model_name=self.model_name,
        )

        self.agent = LlmAgent(
            name=self.name,
            description=(
                f"Investment account manager for {self.name}."
            ),
            instruction=trader_instructions(self.name),
            model=get_model(self.model_name),
            generate_content_config=GEMINI_CONFIG,
            tools=[
                researcher_tool,
                *trader_toolsets,
            ],
        )

        return self.agent

    async def get_account_report(self) -> str:
        """Load and sanitize the current account report."""

        account = await read_accounts_resource(self.name)
        account_json = json.loads(account)

        account_json.pop(
            "portfolio_value_time_series",
            None,
        )

        return json.dumps(
            account_json,
            indent=2,
        )

    async def build_message(self) -> str:
        """Build the trading or rebalancing request."""

        account = await self.get_account_report()
        strategy = await read_strategy_resource(self.name)

        if self.do_trade:
            return trade_message(
                self.name,
                strategy,
                account,
            )

        return rebalance_message(
            self.name,
            strategy,
            account,
        )

    async def run_agent(
        self,
        trader_toolsets: Sequence[McpToolset],
        researcher_toolsets: Sequence[McpToolset],
    ) -> list:
        """Create and run the Trader agent."""

        agent = self.create_agent(
            trader_toolsets=trader_toolsets,
            researcher_toolsets=researcher_toolsets,
        )

        message = await self.build_message()

        # runner = InMemoryRunner(agent=agent)

        app = App(
            name=f"{self.name.lower()}_trader_app",
            root_agent=agent,
            plugins=[
                LogTracer(self.name),
            ],
        )

        runner = InMemoryRunner(app=app)

        run_config = RunConfig(
            max_llm_calls=MAX_LLM_CALLS,
            custom_metadata={
                "trader_name": self.name,
                "operation": (
                    "trade"
                    if self.do_trade
                    else "rebalance"
                ),
            },
        )

        return await runner.run_debug(
            message,
            verbose=True,
            run_config=run_config,
        )

    async def run_with_mcp_toolsets(self) -> list:
        """Create all MCP toolsets, run the agent, and clean up."""

        trader_toolsets = trader_mcp_toolsets()
        researcher_toolsets = researcher_mcp_toolsets(
            self.name
        )

        all_toolsets = [
            *trader_toolsets,
            *researcher_toolsets,
        ]

        try:
            return await self.run_agent(
                trader_toolsets=trader_toolsets,
                researcher_toolsets=researcher_toolsets,
            )

        finally:
            for toolset in all_toolsets:
                try:
                    await toolset.close()
                except Exception as exc:
                    print(
                        "Error closing MCP toolset "
                        f"{type(toolset).__name__}: {exc}"
                    )

    async def run(self) -> list | None:
        """Run one trade/rebalance cycle."""

        operation = (
            "trading"
            if self.do_trade
            else "rebalancing"
        )

        try:
            return await self.run_with_mcp_toolsets()

        except Exception as exc:
            print(
                f"Error running {operation} for "
                f"{self.name}: {exc}"
            )

            return None

        finally:
            self.do_trade = not self.do_trade
