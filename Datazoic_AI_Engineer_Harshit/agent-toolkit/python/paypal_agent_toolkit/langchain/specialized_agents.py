"""Defines the specialized agents behavior for the python/paypal_agent_toolkit/langchain/specialized_agents.py module."""

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


def run_specialized_agent(user_query, category, registry, llm):

    print(f"\n===== {category.upper()} AGENT =====")


    category_mapping = {
        "invoice": "invoices",
        "payment": "orders",
        "dispute": "disputes",
        "report": None,
        "general": None,
    }

    registry_category = category_mapping.get(category)


    selected_tools = registry.search(
        query=user_query,
        top_k=5,
        category=registry_category
    )

    if not selected_tools:
        print("No matching tools found.")
        return {
            "output": "No suitable PayPal tools were found."
        }

    print("\nDiscovered tools:")

    for tool in selected_tools:
        print("-", tool.name)

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are a specialized PayPal assistant.

            Use only the tools provided to you.

            Rules:
            1. Never invent API parameters.
            2. Ask for missing required information.
            3. Never claim success unless the tool confirms it.
            4. Before sending invoices, capturing payments,
               issuing refunds, cancelling transactions,
               or accepting disputes, obtain explicit
               user confirmation.
            5. Do not execute actions if required
               information or authorization is missing.
            """
        ),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(
        llm=llm,
        tools=selected_tools,
        prompt=prompt
    )

    executor = AgentExecutor(
        agent=agent,
        tools=selected_tools,
        verbose=True,
        handle_parsing_errors=True
    )

    result = executor.invoke({
        "input": user_query
    })

    print("\nAgent Output:")
    print(result["output"])

    return result
