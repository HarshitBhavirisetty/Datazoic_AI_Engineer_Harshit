"""Defines the test tool registry behavior for the python/paypal_agent_toolkit/langchain/test_tool_registry.py module."""

import os
from dotenv import load_dotenv

from paypal_agent_toolkit.langchain.toolkit import PayPalToolkit
from paypal_agent_toolkit.langchain.tool_registry import ToolRegistry
from paypal_agent_toolkit.shared.configuration import Configuration, Context

load_dotenv()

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
    client_id=os.getenv("PAYPAL_CLIENT_ID"),
    secret=os.getenv("PAYPAL_CLIENT_SECRET"),
    configuration=configuration,
)

tools = toolkit.get_tools()

registry = ToolRegistry(tools)

print("\nTotal registered tools:", registry.count())

queries = [
    "Create an invoice",
    "Check an open dispute",
    "What was my sales volume?",
    "Check the status of an existing PayPal order",
    "Create a PayPal order",
    "Send an invoice",
    "Capture a PayPal order",
]

for query in queries:
    print("\nUser query:", query)
    results = registry.search(query, top_k=5)

    print("Discovered tools:")

    for tool in results:
        print("-", tool.name)
