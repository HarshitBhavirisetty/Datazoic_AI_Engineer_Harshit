"""Defines the evaluation behavior for the python/paypal_agent_toolkit/langchain/evaluation.py module."""

import json
from pathlib import Path

from paypal_agent_toolkit.langchain.supervisor import supervisor_node
from paypal_agent_toolkit.langchain.integrated_app import registry






BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "evaluation_dataset.json"

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    dataset = json.load(file)

test_cases = dataset["test_cases"]






def get_tool_name(tool):

    if isinstance(tool, dict):
        return tool.get("name", "")

    return getattr(tool, "name", str(tool))






total_tests = len(test_cases)

routing_passed = 0

tool_selection_cases = 0
tool_selection_passed = 0

expected_tool_count = 0
discovered_expected_tool_count = 0

results = []






print("\n======================================")
print(" PAYPAL AGENTIC SYSTEM EVALUATION")
print("======================================")

for test in test_cases:

    test_id = test["id"]
    query = test["query"]

    expected_category = test["expected_category"]
    expected_tools = set(test["expected_tools"])

    print(f"\nTest Case: {test_id}")
    print("User Query:", query)





    routing_result = supervisor_node({
        "user_query": query,
        "category": ""
    })

    actual_category = routing_result["category"]

    routing_correct = (
        actual_category == expected_category
    )

    if routing_correct:
        routing_passed += 1

    print("Expected Agent:", expected_category)
    print("Actual Agent:", actual_category)

    print(
        "Routing Result:",
        "PASS" if routing_correct else "FAIL"
    )





    actual_tools = set()

    if expected_tools:

        discovered_tools = registry.search(
            query,
            top_k=10
        )

        actual_tools = {
            get_tool_name(tool)
            for tool in discovered_tools
        }

        actual_tools.discard("")

        tool_selection_cases += 1
        expected_tool_count += len(expected_tools)

        matched_tools = expected_tools.intersection(
            actual_tools
        )

        discovered_expected_tool_count += len(
            matched_tools
        )

        tool_correct = expected_tools.issubset(
            actual_tools
        )

        if tool_correct:
            tool_selection_passed += 1

        print("Expected Tools:", sorted(expected_tools))
        print("Discovered Tools:", sorted(actual_tools))

        print(
            "Tool Selection Result:",
            "PASS" if tool_correct else "FAIL"
        )

        missing_tools = expected_tools - actual_tools

        if missing_tools:
            print("Missing Tools:", sorted(missing_tools))

    else:

        tool_correct = None

        print("Tool Selection: Skipped for this test")

    results.append({
        "test_id": test_id,
        "query": query,
        "expected_category": expected_category,
        "actual_category": actual_category,
        "routing_result": "PASS" if routing_correct else "FAIL",
        "expected_tools": sorted(expected_tools),
        "discovered_tools": sorted(actual_tools),
        "tool_result": (
            "PASS" if tool_correct else
            "FAIL" if tool_correct is False else
            "SKIPPED"
        )
    })






routing_accuracy = (
    routing_passed / total_tests * 100
    if total_tests else 0
)

tool_selection_accuracy = (
    tool_selection_passed / tool_selection_cases * 100
    if tool_selection_cases else 0
)

tool_discovery_recall = (
    discovered_expected_tool_count / expected_tool_count * 100
    if expected_tool_count else 0
)






print("\n======================================")
print(" EVALUATION KPI REPORT")
print("======================================")

print(
    f"Total Test Cases: {total_tests}"
)

print(
    f"Routing Accuracy: {routing_accuracy:.2f}% "
    f"({routing_passed}/{total_tests})"
)

print(
    f"Tool Selection Accuracy: "
    f"{tool_selection_accuracy:.2f}% "
    f"({tool_selection_passed}/{tool_selection_cases})"
)

print(
    f"Tool Discovery Recall: "
    f"{tool_discovery_recall:.2f}% "
    f"({discovered_expected_tool_count}/{expected_tool_count})"
)






report = {
    "total_test_cases": total_tests,

    "routing_accuracy": round(routing_accuracy, 2),

    "tool_selection_accuracy": round(
        tool_selection_accuracy, 2
    ),

    "tool_discovery_recall": round(
        tool_discovery_recall, 2
    ),

    "routing_passed": routing_passed,

    "tool_selection_passed": tool_selection_passed,

    "results": results
}

REPORT_PATH = BASE_DIR / "evaluation_results.json"

with open(REPORT_PATH, "w", encoding="utf-8") as file:
    json.dump(report, file, indent=4)

print("\nEvaluation report saved to:")
print(REPORT_PATH)

print("\nEvaluation completed.")
