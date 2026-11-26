from google.adk.agents import Agent
from google.adk.tools.mcp_tool import (
    McpToolset,
    StdioConnectionParams,
)
from mcp import StdioServerParameters

import subprocess
from pathlib import Path

from IPython.display import Image, display
import os

INSTRUCTIONS = """
You browse the internet to accomplish your instructions.
Accept cookies and navigate pop-ups as needed.
If one website isn't fruitful, try another.
Be persistent until you have solved your assignment,
trying different options and sites as needed.
When you need to write files, you do that inside the sandbox/ folder only.
"""

TASK = "Find a great recipe for Banoffee Pie, then summarize it in markdown to banoffee.md"

sandbox_path = os.path.abspath(os.path.join(os.getcwd(), "sandbox"))  # the only folder the filesystem server may touch
os.makedirs(sandbox_path, exist_ok=True)


files_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", str(sandbox_path)],
            cwd=str(sandbox_path),  # start the server in the workspace so relative file names resolve there
                ),
        timeout=60,
    )
)

playwright_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            args=[
                "@playwright/mcp@latest",
            ],
        ),
        timeout=60,
    )
)

root_agent = Agent(
    name="investigator",
    instruction=INSTRUCTIONS,
    model="gemini-2.5-flash",
    tools=[
        files_tools,
        playwright_tools,
    ],
)
