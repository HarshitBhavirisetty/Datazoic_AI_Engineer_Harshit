"""Defines the app agent behavior for the python/examples/langchain/app_agent.py module."""

import os
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from paypal_agent_toolkit.langchain.toolkit import PayPalToolkit
from paypal_agent_toolkit.langchain.tool_registry import ToolRegistry
from paypal_agent_toolkit.shared.configuration import Configuration, Context






load_dotenv()

PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID")
PAYPAL_CLIENT_SECRET = os.getenv("PAYPAL_CLIENT_SECRET")

if not os.getenv("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY is missing from .env")

if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
    raise ValueError("PayPal credentials are missing from .env")






llm = ChatGroq(
    temperature=0.3,
    model="openai/gpt-oss-120b"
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
    context=Context(sandbox=True)
)






toolkit = PayPalToolkit(
    client_id=PAYPAL_CLIENT_ID,
    secret=PAYPAL_CLIENT_SECRET,
    configuration=configuration
)

all_tools = toolkit.get_tools()

print("\nTotal available PayPal tools:", len(all_tools))






registry = ToolRegistry(all_tools)

print("Total registered tools:", registry.count())






def run_agent(user_query):

    print("\nUser Query:", user_query)


    selected_tools = registry.search(
        query=user_query,
        top_k=5
    )

    if not selected_tools:
        print("\nNo relevant PayPal tools found.")
        return


    print("\nDiscovered Tools:")

    for tool in selected_tools:
        print("-", tool.name)

    print(
        f"\nSelected {len(selected_tools)} "
        f"tools out of {len(all_tools)} available tools."
    )


    prompt_template = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are a helpful PayPal assistant.

            Use only the tools provided to you.

            Follow these rules:

            1. Select the appropriate tool for the user's request.
            2. Never invent missing API parameters.
            3. Ask the user for missing required information.
            4. Never claim an API operation succeeded unless
               the tool confirms success.
            5. Before sending invoices, capturing payments,
               issuing refunds, cancelling transactions,
               or accepting disputes, obtain explicit
               user confirmation.
            6. If no available tool can perform the task,
               explain the limitation.
            """
        ),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])


    agent = create_tool_calling_agent(
        llm=llm,
        tools=selected_tools,
        prompt=prompt_template
    )


    agent_executor = AgentExecutor(
        agent=agent,
        tools=selected_tools,
        verbose=True,
        handle_parsing_errors=True
    )


    result = agent_executor.invoke({
        "input": user_query
    })

    print("\nAgent Output:")
    print(result["output"])

    return result






if __name__ == "__main__":

    print("\n===== PayPal Intelligent Agent =====")

    while True:

        user_query = input(
            "\nEnter your PayPal request (or type 'exit'): "
        ).strip()

        if user_query.lower() == "exit":
            print("Exiting PayPal Agent.")
            break

        if not user_query:
            print("Please enter a request.")
            continue

        try:
            run_agent(user_query)

        except Exception as error:
            print("\nAgent Error:", str(error))
