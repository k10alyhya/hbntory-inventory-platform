#!/usr/bin/env python3
"""AI agent that answers visitor questions with the Product MCP tools."""
import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool import StreamableHTTPConnectionParams
from google.genai import types

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "ollama_chat/qwen2.5:7b")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")
APP_NAME = "hbntory_ai"
USER_ID = "visitor"

# The only tools the agent may use (the six tools of BE-06)
TOOL_NAMES = [
    "search_products",
    "list_products",
    "get_product_details",
    "get_product_availability",
    "get_branch_stock",
    "find_branches_for_order",
]

INSTRUCTION = """
You are the HBntory store assistant. You answer visitor questions about
products and branch stock, using ONLY the results of your tools.

Tools:
- search_products(query): find products by a keyword (name, brand or tag).
- list_products: list catalog products when there is no keyword.
- get_product_details(sku): details of one product by its SKU.
- get_product_availability(sku): which branches have ONE product, and how
  many. Use it when the question names a product, even if it says
  "each branch" or "which branch".
- get_branch_stock(branch_name): which products ONE branch has. Use it only
  when the question names a branch.
- find_branches_for_order(items): which branch or branches can serve a list
  of products and quantities.

Rules:
- A SKU looks like HB-LAP-1001. A SKU is never a branch name.
- You MUST call a tool before you answer any question about products,
  branches or stock.
- If the visitor gives a product name instead of a SKU, call
  search_products first to find the SKU.
- Use only product names, prices, quantities and branch names that appear
  in tool results. Never invent them.
- If a tool result has no product name, give the SKU only. Do not guess
  what the product is from its SKU.
- If a tool returns "found": false, say that the product or branch you
  asked the tool about was not found. Do not guess the reason.
- If a tool returns "error", say the information is not available right now.
- A product in the catalog is not always in stock. Never say a product is
  available or in stock unless a stock tool returned its quantity.
- If the question is not about products, branches or stock, say you can only
  help with product details, product availability, branch stock and
  shopping lists. Do not call a tool for it.
- Answer in the same language as the question, in 1 to 4 short
  sentences.
- Do not ask the visitor questions.
"""


def build_agent():
    """Create the agent and its connection to the MCP server.

    Returns (agent, toolset). A new connection is opened for every
    question (DECISIONS.md, D3).
    """
    toolset = McpToolset(
        connection_params=StreamableHTTPConnectionParams(url=MCP_SERVER_URL),
        tool_filter=TOOL_NAMES,
    )
    agent = Agent(
        name="hbntory_assistant",
        model=LiteLlm(model=MODEL_NAME),
        description="Answers visitor questions about products and stock.",
        instruction=INSTRUCTION,
        tools=[toolset],
        generate_content_config=types.GenerateContentConfig(temperature=0),
    )
    return agent, toolset


async def ask_agent(question):
    """Send one question to a new agent and return (answer, tools_used)."""
    agent, toolset = build_agent()
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    try:
        # Fail fast if the MCP server is down: ADK would otherwise run the
        # model with no tools, and the model could invent data.
        await toolset.get_tools()
        session = await runner.session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID
        )
        message = types.Content(role="user", parts=[types.Part(text=question)])
        answer = ""
        tools_used = []
        async for event in runner.run_async(
            user_id=USER_ID, session_id=session.id, new_message=message
        ):
            for call in event.get_function_calls():
                tools_used.append(call.name)
            if event.is_final_response() and event.content:
                if event.content.parts:
                    answer = event.content.parts[0].text or ""
    finally:
        # Closes the MCP connection opened for this question
        await runner.close()
    return answer, tools_used
