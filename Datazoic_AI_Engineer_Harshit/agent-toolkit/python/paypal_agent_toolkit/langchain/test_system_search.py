"""Defines the test system search behavior for the python/paypal_agent_toolkit/langchain/test_system_search.py module."""

import os
from pathlib import Path

from dotenv import load_dotenv

from paypal_agent_toolkit.langchain.toolkit import PayPalToolkit
from paypal_agent_toolkit.langchain.tool_registry import ToolRegistry
from paypal_agent_toolkit.langchain.system_search_tool import (
    create_system_search_tool,
)
from paypal_agent_toolkit.shared.configuration import Configuration, Context






PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_PATH = PROJECT_ROOT / "examples" / "langchain" / ".env"

load_dotenv(dotenv_path=ENV_PATH)

PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID")
PAYPAL_CLIENT_SECRET = os.getenv("PAYPAL_CLIENT_SECRET")

if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
    raise ValueError("PayPal credentials are missing from .env")






configuration = Configuration(
    actions={
        "orders": {
            "create": True,
            "get": True,
            "capture": True,
        },
        "invoices": {
            "create": True,
            "get": True,
            "list": True,
            "send": True,
        },
        "disputes": {
            "list": True,
            "get": True,
        },
        "transactions": {
            "list": True,
        },
        "insights": {
            "get": True,
        },
    },
    context=Context(sandbox=True),
)






toolkit = PayPalToolkit(
    client_id=PAYPAL_CLIENT_ID,
    secret=PAYPAL_CLIENT_SECRET,
    configuration=configuration,
)

all_tools = toolkit.get_tools()

registry = ToolRegistry(all_tools)

print("\nTotal registered tools:", registry.count())






system_search = create_system_search_tool(registry)

print("\nSystem Search Tool initialized successfully.")






test_queries = [
    "What invoice tools are available?",
    "Find dispute tools",
    "What tools are available?",
    "How many tools are registered?",
    "Can I create an invoice?",
]

for query in test_queries:

    print("\n====================================")
    print("User Query:", query)
    print("====================================")

    result = system_search.invoke({
        "query": query
    })

    print(result)
