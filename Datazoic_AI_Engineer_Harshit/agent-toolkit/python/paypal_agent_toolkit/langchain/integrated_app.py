"""Defines the integrated app behavior for the python/paypal_agent_toolkit/langchain/integrated_app.py module."""

import os
import re
import operator
import time
import sqlite3

from functools import wraps
from pathlib import Path
from typing import TypedDict, Annotated

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from paypal_agent_toolkit.langchain.toolkit import PayPalToolkit
from paypal_agent_toolkit.langchain.tool_registry import ToolRegistry

from paypal_agent_toolkit.langchain.specialized_agents import (
    run_specialized_agent,
)

from paypal_agent_toolkit.langchain.supervisor import (
    supervisor_node,
    route_request,
)

from paypal_agent_toolkit.langchain.rag_tool import (
    search_paypal_knowledge_base,
)

from paypal_agent_toolkit.langchain.system_search_tool import (
    create_system_search_tool,
)

from paypal_agent_toolkit.shared.configuration import Configuration, Context






project_root = Path(__file__).resolve().parents[2]

env_path = project_root / "examples" / "langchain" / ".env"

load_dotenv(dotenv_path=env_path)

PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID")
PAYPAL_CLIENT_SECRET = os.getenv("PAYPAL_CLIENT_SECRET")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env")

if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
    raise ValueError("PayPal credentials are missing from .env")






llm = ChatGroq(
    temperature=0.3,
    model="openai/gpt-oss-120b",
)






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

print("\nTotal available PayPal tools:", len(all_tools))
print("Total registered tools:", registry.count())






system_search_tool = create_system_search_tool(registry)

print("System Search Tool initialized successfully.")






class IntegratedState(TypedDict, total=False):

    user_query: str
    original_query: str
    category: str
    agent_output: str

    conversation_history: Annotated[list, operator.add]






def get_conversation_history(state: IntegratedState):
    """Retrieve conversation history."""

    return state.get("conversation_history", [])


def extract_requested_amount(history):
    """
    Extract monetary amounts explicitly mentioned
    by the user in previous messages.
    """

    user_messages = [
        str(turn.get("user", ""))
        for turn in history
    ]

    combined_text = " ".join(user_messages)

    patterns = [
        r"\$\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)",
        r"\bUSD\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)",
        r"\b(\d+(?:,\d{3})*(?:\.\d{1,2})?)\s*(?:USD|dollars?)\b",
    ]

    amounts = []

    for pattern in patterns:

        matches = re.findall(
            pattern,
            combined_text,
            re.IGNORECASE
        )

        amounts.extend(matches)

    if not amounts:
        return None

    return amounts[-1].replace(",", "")


def extract_recipient_email(history):
    """Extract an email address from previous user messages."""

    for turn in reversed(history):

        user_message = str(turn.get("user", ""))

        match = re.search(
            r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
            user_message
        )

        if match:
            return match.group(0)

    return None


def build_contextual_query(state: IntegratedState) -> str:
    """
    Add previous conversation and extracted details
    to the current agent request.
    """

    history = get_conversation_history(state)

    if not history:
        return state["user_query"]

    recent_history = history[-4:]

    context = "\nPREVIOUS CONVERSATION:\n"

    for turn in recent_history:

        context += f"\nUser: {turn.get('user', '')}\n"

        previous_response = str(
            turn.get("assistant", "")
        )[:1200]

        context += f"Assistant: {previous_response}\n"

    requested_amount = extract_requested_amount(history)

    recipient_email = extract_recipient_email(history)

    context += "\nREMEMBERED DETAILS:\n"

    if requested_amount is not None:

        context += (
            f"- Previously requested amount: "
            f"${requested_amount}\n"
        )

    if recipient_email:

        context += (
            f"- Previously supplied recipient email: "
            f"{recipient_email}\n"
        )

    context += """
IMPORTANT INSTRUCTIONS:
1. Use previously supplied information when answering follow-up questions.
2. Do not ask again for information already provided.
3. Distinguish between a requested amount and an actual completed transaction.
4. Never claim an invoice was created unless PayPal confirms successful creation.
5. Never invent missing invoice details.
"""

    contextual_query = (
        context
        + "\nCURRENT USER REQUEST:\n"
        + state["user_query"]
    )

    return contextual_query






def looks_like_follow_up(query: str) -> bool:
    """Identify short replies belonging to an earlier request."""

    query_lower = query.strip().lower()

    if re.search(
        r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
        query_lower
    ):
        return True

    follow_up_phrases = [
        "it is",
        "it's",
        "the email is",
        "email is",
        "use this",
        "use it",
        "same one",
        "that one",
        "yes",
        "no",
        "correct",
        "continue",
        "go ahead",
        "the amount is",
        "currency is",
        "recipient is",
        "name is",
    ]

    if any(
        phrase in query_lower
        for phrase in follow_up_phrases
    ):
        return True

    domain_words = {
        "invoice", "invoices",
        "order", "orders",
        "payment", "payments",
        "dispute", "disputes",
        "transaction", "transactions",
        "sales", "report", "reports",
        "paypal", "sandbox",
        "tools", "apis",
    }

    words = set(
        re.findall(r"[a-z0-9]+", query_lower)
    )

    if len(words) <= 4 and not words.intersection(domain_words):
        return True

    return False






def is_amount_recall_question(query: str) -> bool:
    """Identify questions asking about a previous amount."""

    query_lower = query.lower()

    amount_words = [
        "amount",
        "how much",
        "price",
        "cost",
        "total",
    ]

    return any(
        word in query_lower
        for word in amount_words
    )


def memory_recall_node(state: IntegratedState):
    """
    Answer previous amount questions directly
    using stored conversation information.
    """

    history = get_conversation_history(state)

    requested_amount = extract_requested_amount(history)

    if requested_amount is None:

        answer = (
            "I couldn't find a previously requested "
            "amount in this conversation."
        )

    else:

        answer = (
            f"You initially requested an invoice for "
            f"${requested_amount}. This is the amount "
            f"you requested, not a confirmed invoice total. "
            f"The earlier conversation shows that additional "
            f"invoice details were still being collected. "
            f"No successful invoice creation was confirmed "
            f"in those responses."
        )

    print("\n===== CONVERSATION MEMORY AGENT =====")

    return {
        "agent_output": answer,
        "category": "memory_recall",
    }






def memory_aware_supervisor(state: IntegratedState):
    """
    Route follow-ups using conversation history.
    """

    history = get_conversation_history(state)

    current_query = state["user_query"]

    if (
        history
        and is_amount_recall_question(current_query)
        and extract_requested_amount(history) is not None
    ):

        print(
            "\nPrevious amount found in conversation memory."
        )

        return {
            "category": "memory_recall"
        }

    if not (
        history
        and looks_like_follow_up(current_query)
    ):

        return supervisor_node(state)

    previous_category = history[-1].get(
        "category",
        "general"
    )

    supported_categories = {
        "invoice",
        "payment",
        "dispute",
        "report",
        "knowledge",
        "system_search",
        "general",
    }

    if previous_category in supported_categories:

        print(
            "\nFollow-up detected. "
            "Reusing previous category:",
            previous_category
        )

        return {
            "category": previous_category
        }

    return supervisor_node(state)






def is_transient_error(error: Exception) -> bool:
    """Identify errors that are usually temporary."""

    error_name = type(error).__name__.lower()
    message = str(error).lower()

    indicators = (
        "timeout",
        "connection",
        "ratelimit",
        "rate limit",
        "serviceunavailable",
        "internalserver",
        "temporarily unavailable",
        "status code 429",
        "status code 500",
        "status code 502",
        "status code 503",
        "status code 504",
    )

    return (
        isinstance(error, (TimeoutError, ConnectionError))
        or any(
            term in error_name or term in message
            for term in indicators
        )
    )


def safe_node(retries: int = 0, retry_transient: bool = False):
    """
    Convert node failures into safe user-facing messages.
    Automatic retries are reserved for read-only nodes.
    """

    def decorator(node_function):

        @wraps(node_function)
        def wrapper(state: IntegratedState):

            attempts = retries + 1 if retry_transient else 1

            for attempt in range(1, attempts + 1):

                try:
                    return node_function(state)

                except Exception as error:

                    should_retry = (
                        retry_transient
                        and attempt < attempts
                        and is_transient_error(error)
                    )

                    if should_retry:

                        wait_seconds = 2 ** (attempt - 1)

                        print(
                            f"Temporary error in {node_function.__name__}: "
                            f"{type(error).__name__}. Retrying in "
                            f"{wait_seconds}s ({attempt}/{retries})."
                        )

                        time.sleep(wait_seconds)

                        continue

                    print(
                        f"Error in {node_function.__name__}: "
                        f"{type(error).__name__}: {error}"
                    )

                    return {
                        "agent_output": (
                            "I couldn't complete this request because a "
                            "system or service error occurred. Please try "
                            "again. If this involved creating, sending, "
                            "capturing, or changing a PayPal transaction, "
                            "check its status before retrying to avoid a "
                            "duplicate action."
                        )
                    }

            return {
                "agent_output": (
                    "The service is temporarily unavailable. "
                    "Please try again later."
                )
            }

        return wrapper

    return decorator






@safe_node()
def invoice_node(state: IntegratedState):

    print("\n===== INVOICE AGENT =====")

    contextual_query = build_contextual_query(state)

    result = run_specialized_agent(
        user_query=contextual_query,
        category="invoice",
        registry=registry,
        llm=llm,
    )

    return {
        "agent_output": str(result.get("output", ""))
    }






@safe_node()
def payment_node(state: IntegratedState):

    print("\n===== PAYMENT AGENT =====")

    contextual_query = build_contextual_query(state)

    result = run_specialized_agent(
        user_query=contextual_query,
        category="payment",
        registry=registry,
        llm=llm,
    )

    return {
        "agent_output": str(result.get("output", ""))
    }






@safe_node()
def dispute_node(state: IntegratedState):

    print("\n===== DISPUTE AGENT =====")

    contextual_query = build_contextual_query(state)

    result = run_specialized_agent(
        user_query=contextual_query,
        category="dispute",
        registry=registry,
        llm=llm,
    )

    return {
        "agent_output": str(result.get("output", ""))
    }






@safe_node()
def report_node(state: IntegratedState):

    print("\n===== REPORTS AGENT =====")

    contextual_query = build_contextual_query(state)

    result = run_specialized_agent(
        user_query=contextual_query,
        category="report",
        registry=registry,
        llm=llm,
    )

    return {
        "agent_output": str(result.get("output", ""))
    }






@safe_node(retries=2, retry_transient=True)
def knowledge_node(state: IntegratedState):

    print("\n===== RAG KNOWLEDGE AGENT =====")



    current_query = state["user_query"].strip()

    print("RAG Search Query:", current_query)

    result = search_paypal_knowledge_base.invoke({
        "query": current_query
    })

    return {
        "agent_output": str(result)
    }






@safe_node(retries=2, retry_transient=True)
def system_search_node(state: IntegratedState):

    print("\n===== SYSTEM SEARCH AGENT =====")

    contextual_query = build_contextual_query(state)

    result = system_search_tool.invoke({
        "query": contextual_query
    })

    return {
        "agent_output": str(result)
    }






def general_node(state: IntegratedState):

    message = (
        "I can help with PayPal invoices, orders, "
        "disputes, sales reports, PayPal documentation, "
        "and available system capabilities. "
        "Please provide a related request."
    )

    print("\n===== GENERAL AGENT =====")

    return {
        "agent_output": message
    }






def save_conversation(state: IntegratedState):
    """Save the current conversation turn."""

    category = state.get("category", "general")

    if category == "memory_recall":

        history = get_conversation_history(state)

        if history:
            category = history[-1].get(
                "category",
                "invoice"
            )
        else:
            category = "general"

    conversation_entry = {
        "user": state.get(
            "original_query",
            state["user_query"]
        ),
        "assistant": state.get(
            "agent_output",
            ""
        ),
        "category": category,
    }

    print("\nConversation turn saved successfully.")

    return {
        "conversation_history": [conversation_entry]
    }






workflow = StateGraph(IntegratedState)

workflow.add_node(
    "supervisor",
    memory_aware_supervisor
)

workflow.add_node("invoice", invoice_node)
workflow.add_node("payment", payment_node)
workflow.add_node("dispute", dispute_node)
workflow.add_node("report", report_node)

workflow.add_node("knowledge", knowledge_node)
workflow.add_node("system_search", system_search_node)

workflow.add_node("general", general_node)

workflow.add_node("memory_recall", memory_recall_node)

workflow.add_node("save_conversation", save_conversation)






workflow.add_edge(START, "supervisor")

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
        "memory_recall": "memory_recall",
    },
)






workflow.add_edge("invoice", "save_conversation")
workflow.add_edge("payment", "save_conversation")
workflow.add_edge("dispute", "save_conversation")
workflow.add_edge("report", "save_conversation")

workflow.add_edge("knowledge", "save_conversation")
workflow.add_edge("system_search", "save_conversation")

workflow.add_edge("general", "save_conversation")
workflow.add_edge("memory_recall", "save_conversation")

workflow.add_edge("save_conversation", END)






checkpoint_db_path = (
    Path(__file__).resolve().parent
    / "paypal_checkpoints.sqlite"
)

connection = sqlite3.connect(
    str(checkpoint_db_path),
    check_same_thread=False
)

memory = SqliteSaver(connection)


memory.setup()

app = workflow.compile(
    checkpointer=memory
)

print("\nPersistent SQLite conversation memory initialized.")
print("Database location:", checkpoint_db_path)






if __name__ == "__main__":

    print("\n===== PAYPAL INTEGRATED AGENTIC SYSTEM =====")

    print("\nAvailable agents:")

    print("1. Invoice Agent")
    print("2. Payment Agent")
    print("3. Dispute Agent")
    print("4. Reports Agent")
    print("5. RAG Knowledge Agent")
    print("6. System Search Agent")
    print("7. General Agent")
    print("8. Conversation Memory Agent")


    thread_id = "paypal-session-1"

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    print("\nConversation session:", thread_id)
    print("Persistent conversation memory is active.")

    try:

        while True:

            user_query = input(
                "\nEnter your PayPal request (or type 'exit'): "
            ).strip()

            if user_query.lower() == "exit":

                print("\nExiting PayPal Agentic System.")

                break

            if not user_query:

                print("Please enter a request.")

                continue

            try:

                result = app.invoke(
                    {
                        "user_query": user_query,
                        "original_query": user_query,
                        "category": "",
                        "agent_output": "",
                    },
                    config=config
                )

                print("\n===== FINAL RESPONSE =====")

                print(result.get("agent_output", ""))

                history = result.get(
                    "conversation_history",
                    []
                )

                print(
                    "\nTotal conversation turns:",
                    len(history)
                )

            except Exception as error:

                print("\nApplication Error:", str(error))
                print("Please try your request again.")

    except KeyboardInterrupt:

        print("\nApplication interrupted.")

    finally:

        connection.close()

        print("\nSQLite database connection closed.")
