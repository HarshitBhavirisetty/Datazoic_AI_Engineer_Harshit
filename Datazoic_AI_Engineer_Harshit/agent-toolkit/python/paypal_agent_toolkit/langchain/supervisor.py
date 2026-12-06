"""Defines the supervisor behavior for the python/paypal_agent_toolkit/langchain/supervisor.py module."""

import re
from typing import TypedDict

from langgraph.graph import StateGraph, START, END






class SupervisorState(TypedDict):
    user_query: str
    category: str






def supervisor_node(state: SupervisorState):

    query = state["user_query"].lower().strip()


    normalized_query = re.sub(
        r"[^\w\s]",
        " ",
        query
    )

    query_words = normalized_query.split()





    system_search_keywords = [
        "available tools",
        "what tools",
        "which tools",
        "find tools",
        "search tools",
        "list tools",
        "show tools",
        "registered tools",
        "tool registry",
        "tool count",
        "how many tools",
        "system capabilities",
        "available apis",
        "what apis",
        "which apis",
        "find api",
        "search api",
        "list api",
        "show api",
    ]


    tool_discovery_actions = [
        "find",
        "search",
        "list",
        "show",
        "discover",
        "available",
    ]


    has_tool_or_api = any(
        word in query_words
        for word in [
            "tool",
            "tools",
            "api",
            "apis",
        ]
    )


    has_discovery_action = any(
        action in query_words
        for action in tool_discovery_actions
    )


    has_system_search_keyword = any(
        keyword in normalized_query
        for keyword in system_search_keywords
    )





    knowledge_keywords = [
        "what is",
        "what are",
        "explain",
        "difference",
        "how does",
        "how do",
        "documentation",
        "meaning",
        "guide",
        "what does",
        "why does",
        "tell me about",
    ]








    if (
        has_system_search_keyword
        or (
            has_tool_or_api
            and has_discovery_action
        )
    ):
        category = "system_search"



    elif any(
        keyword in normalized_query
        for keyword in knowledge_keywords
    ):
        category = "knowledge"



    elif any(
        word in query_words
        for word in [
            "invoice",
            "invoices",
            "billing",
            "bill",
            "bills",
        ]
    ):
        category = "invoice"



    elif any(
        word in query_words
        for word in [
            "payment",
            "payments",
            "order",
            "orders",
            "pay",
            "capture",
            "refund",
        ]
    ):
        category = "payment"



    elif any(
        word in query_words
        for word in [
            "dispute",
            "disputes",
            "claim",
            "claims",
        ]
    ):
        category = "dispute"



    elif any(
        word in query_words
        for word in [
            "sales",
            "revenue",
            "report",
            "reports",
            "volume",
            "transaction",
            "transactions",
        ]
    ):
        category = "report"



    else:
        category = "general"

    print(
        "\nSupervisor identified category:",
        category
    )

    return {
        "category": category
    }






def route_request(state: SupervisorState):

    return state["category"]






def invoice_agent(state: SupervisorState):

    print("Invoice Agent selected")

    return {}


def payment_agent(state: SupervisorState):

    print("Payment Agent selected")

    return {}


def dispute_agent(state: SupervisorState):

    print("Dispute Agent selected")

    return {}


def report_agent(state: SupervisorState):

    print("Reports Agent selected")

    return {}


def knowledge_agent(state: SupervisorState):

    print("RAG Knowledge Agent selected")

    return {}


def system_search_agent(state: SupervisorState):

    print("System Search Agent selected")

    return {}


def general_agent(state: SupervisorState):

    print("General Agent selected")

    return {}






workflow = StateGraph(SupervisorState)


workflow.add_node(
    "supervisor",
    supervisor_node
)


workflow.add_node(
    "invoice",
    invoice_agent
)

workflow.add_node(
    "payment",
    payment_agent
)

workflow.add_node(
    "dispute",
    dispute_agent
)

workflow.add_node(
    "report",
    report_agent
)


workflow.add_node(
    "knowledge",
    knowledge_agent
)


workflow.add_node(
    "system_search",
    system_search_agent
)


workflow.add_node(
    "general",
    general_agent
)






workflow.add_edge(
    START,
    "supervisor"
)

workflow.add_conditional_edges(
    "supervisor",
    route_request,
    {
        "invoice": "invoice",
        "payment": "payment",
        "dispute": "dispute",
        "report": "report",
        "knowledge": "knowledge",
        "system_search": "system_search",
        "general": "general",
    }
)






workflow.add_edge("invoice", END)

workflow.add_edge("payment", END)

workflow.add_edge("dispute", END)

workflow.add_edge("report", END)

workflow.add_edge("knowledge", END)

workflow.add_edge("system_search", END)

workflow.add_edge("general", END)






supervisor_graph = workflow.compile()






if __name__ == "__main__":

    print(
        "===== PayPal LangGraph Supervisor ====="
    )

    while True:

        query = input(
            "\nEnter your request (or type 'exit'): "
        ).strip()

        if query.lower() == "exit":

            print("Exiting Supervisor.")

            break

        if not query:

            print("Please enter a request.")

            continue

        result = supervisor_graph.invoke({
            "user_query": query,
            "category": ""
        })

        print(
            "\nFinal category:",
            result["category"]
        )
