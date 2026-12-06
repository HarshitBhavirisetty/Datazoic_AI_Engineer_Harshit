"""Defines the system search tool behavior for the python/paypal_agent_toolkit/langchain/system_search_tool.py module."""

import re

from langchain_core.tools import tool


class SystemSearch:

    def __init__(self, registry):
        self.registry = registry





    def search_tools(self, query: str, top_k: int = 5):

        results = self.registry.search(
            query=query,
            top_k=top_k
        )

        if not results:
            return "No matching system tools were found."

        response = "Matching system tools:\n\n"

        for index, item in enumerate(results, start=1):

            response += (
                f"{index}. Tool Name: {item.name}\n"
                f"   API Method: {item.method}\n"
                f"   Description: {item.description}\n\n"
            )

        return response





    def list_all_tools(self):

        tools = self.registry.list_tools()

        if not tools:
            return "No tools are registered."

        response = "Registered System Tools:\n\n"

        for index, item in enumerate(tools, start=1):

            response += (
                f"{index}. {item['name']}\n"
                f"   Method: {item['method']}\n"
                f"   Category: {item['category']}\n"
                f"   Description: {item['description']}\n\n"
            )

        return response





    def search_by_category(self, category: str):

        tools = [
            item
            for item in self.registry.list_tools()
            if item["category"].lower() == category.lower()
        ]

        if not tools:
            return f"No tools found in category: {category}"

        response = f"Tools in category '{category}':\n\n"

        for item in tools:

            response += (
                f"Tool: {item['name']}\n"
                f"Method: {item['method']}\n"
                f"Description: {item['description']}\n\n"
            )

        return response





    def get_tool_count(self):

        return (
            f"Total registered system tools: "
            f"{self.registry.count()}"
        )






def create_system_search_tool(registry):

    system_search = SystemSearch(registry)


    category_aliases = {
        "invoices": [
            "invoice",
            "invoices",
            "billing",
            "bill",
            "bills"
        ],

        "orders": [
            "order",
            "orders",
            "purchase",
            "purchases",
            "checkout"
        ],

        "disputes": [
            "dispute",
            "disputes",
            "complaint",
            "complaints",
            "chargeback",
            "chargebacks"
        ],

        "transactions": [
            "transaction",
            "transactions",
            "payment",
            "payments"
        ],

        "insights": [
            "insight",
            "insights",
            "analytics",
            "metric",
            "metrics"
        ],

        "shipments": [
            "shipment",
            "shipments",
            "delivery",
            "tracking"
        ],

        "products": [
            "product",
            "products",
            "item",
            "items",
            "catalog"
        ],

        "subscriptions": [
            "subscription",
            "subscriptions",
            "recurring",
            "membership"
        ]
    }

    @tool
    def system_search_tool(query: str) -> str:
        """
        Search the PayPal system tool registry.

        Find available API capabilities, discover tools
        by user query, list registered tools, or search
        by category.

        Supports category aliases such as invoice,
        billing, dispute, payment, analytics and others.

        This tool only discovers system capabilities.
        It does not execute PayPal API operations.
        """

        normalized_query = query.lower().strip()


        cleaned_query = re.sub(
            r"[^\w\s]",
            " ",
            normalized_query
        )

        query_words = set(cleaned_query.split())





        all_tools_phrases = [
            "list all tools",
            "all available tools",
            "all registered tools",
            "what tools are available",
            "show all tools"
        ]

        if any(
            phrase in normalized_query
            for phrase in all_tools_phrases
        ):

            return system_search.list_all_tools()





        count_phrases = [
            "how many tools",
            "tool count",
            "number of tools"
        ]

        if any(
            phrase in normalized_query
            for phrase in count_phrases
        ):

            return system_search.get_tool_count()





        for category, aliases in category_aliases.items():

            if any(
                alias in query_words
                for alias in aliases
            ):

                return system_search.search_by_category(
                    category
                )





        return system_search.search_tools(query)

    return system_search_tool
