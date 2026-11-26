from google.adk.agents import Agent
from google.adk.tools import google_search

INSTRUCTIONS = """
You are a research assistant.

You MUST search the web using Google Search before answering.

Produce a concise summary of the results:
- using bullet points
- max 5 bullets
- <300 words
- Capture main points only
- Succinct, telegraphic writing
- No commentary outside the summary
"""

search_agent = Agent(
    name="SearchAgent",
    instruction=INSTRUCTIONS,
    tools=[google_search],
    model="gemini-2.5-pro",
)