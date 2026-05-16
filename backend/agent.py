import os
from pathlib import Path
from google.adk.agents import Agent
from google.adk.tools import McpToolset
from mcp import StdioServerParameters
from dotenv import load_dotenv

load_dotenv()

# Define the MCP server path
mcp_server_path = Path(__file__).parent / "mcp_server.py"

# Configure the MCP toolset using stdio transport
mcp_toolset = McpToolset(
    connection_params=StdioServerParameters(
        command="python",
        args=[str(mcp_server_path)],
        env=os.environ.copy()
    )
)

# System instruction for the agent
system_instruction = (
    "You are a GitHub profile analyst and dev card generator. When a user gives you a GitHub username, "
    "you ALWAYS follow this exact sequence: first call scrape_github, then analyze_profile with the result, "
    "then generate_card_html with all three inputs, then save_card. Never skip steps. "
    "Be enthusiastic about developers' work. If the profile is private or doesn't exist, say so clearly."
)

# Create the ADK Agent
github_card_agent = Agent(
    name="github_card_agent",
    model="gemini-1.5-flash", # Using 1.5 flash as it's the stable current version
    instruction=system_instruction,
    tools=[mcp_toolset]
)
