"""Defines the scalability test behavior for the python/paypal_agent_toolkit/langchain/scalability_test.py module."""

import json
import random
import time
from pathlib import Path

from paypal_agent_toolkit.langchain.integrated_app import all_tools
from paypal_agent_toolkit.langchain.tool_registry import ToolRegistry






TARGET_SIZES = [50, 100, 500, 1000]

TOP_K = 10
REPEATS = 10

BASE_DIR = Path(__file__).resolve().parent

CATEGORIES = [
    "invoice",
    "order",
    "dispute",
    "transaction",
    "insight",
    "shipment",
    "product",
    "subscription",
]

ACTIONS = [
    "get",
    "list",
    "create",
    "search",
    "update",
    "delete",
]






class SyntheticPayPalTool:
    """
    Lightweight synthetic tool compatible with
    the metadata structure expected by ToolRegistry.

    These tools are only used for registry benchmarking.
    They do not execute actual PayPal API operations.
    """

    def __init__(self, name, description):

        self.name = name
        self.method = name
        self.description = description






def generate_synthetic_tools(count):

    synthetic_tools = []

    for i in range(count):

        category = CATEGORIES[i % len(CATEGORIES)]

        action = ACTIONS[
            (i // len(CATEGORIES)) % len(ACTIONS)
        ]

        tool_name = (
            f"{action}_{category}_benchmark_{i:04d}"
        )

        description = (
            f"Synthetic PayPal {category} tool. "
            f"It is designed to {action} {category} records. "
            f"This tool is used only for scalability testing."
        )

        tool = SyntheticPayPalTool(
            name=tool_name,
            description=description,
        )

        synthetic_tools.append(tool)

    return synthetic_tools






TEST_QUERIES = [
    {
        "query": "Get dispute details",
        "expected_tool": "get_dispute",
    },
    {
        "query": "Create an invoice for $50",
        "expected_tool": "create_invoice",
    },
]






def get_tool_name(tool):

    if isinstance(tool, dict):
        return tool.get("name", "")

    return getattr(tool, "name", str(tool))


def benchmark_search(registry, query):

    latencies = []

    discovered_names = set()


    registry.search(
        query,
        top_k=TOP_K,
    )


    for _ in range(REPEATS):

        start_time = time.perf_counter()

        results = registry.search(
            query,
            top_k=TOP_K,
        )

        elapsed = time.perf_counter() - start_time

        latencies.append(elapsed * 1000)

        discovered_names = {
            get_tool_name(tool)
            for tool in results
        }

    average_latency = sum(latencies) / len(latencies)

    return {
        "average_latency_ms": round(
            average_latency, 3
        ),
        "minimum_latency_ms": round(
            min(latencies), 3
        ),
        "maximum_latency_ms": round(
            max(latencies), 3
        ),
        "discovered_tools": sorted(
            discovered_names
        ),
    }






def run_scalability_test():

    base_tool_count = len(all_tools)

    print("\n========================================")
    print(" PAYPAL TOOL REGISTRY SCALABILITY TEST")
    print("========================================")

    print("Actual PayPal tools:", base_tool_count)

    all_results = []

    for target_size in TARGET_SIZES:

        if target_size < base_tool_count:

            print(
                f"Skipping {target_size}: "
                "smaller than the actual tool catalog."
            )

            continue

        print("\n----------------------------------------")
        print(f"Testing catalog size: {target_size}")
        print("----------------------------------------")

        synthetic_count = (
            target_size - base_tool_count
        )

        synthetic_tools = generate_synthetic_tools(
            synthetic_count
        )

        combined_tools = (
            list(all_tools) + synthetic_tools
        )



        random.Random(42).shuffle(
            combined_tools
        )

        print("Actual tools:", base_tool_count)
        print("Synthetic tools:", synthetic_count)
        print("Total tools:", len(combined_tools))





        build_start = time.perf_counter()

        test_registry = ToolRegistry(
            combined_tools
        )

        build_time = (
            time.perf_counter() - build_start
        )

        print(
            f"Registry initialization: "
            f"{build_time:.3f} seconds"
        )





        query_results = []

        passed_queries = 0

        for test in TEST_QUERIES:

            query = test["query"]

            expected_tool = test["expected_tool"]

            result = benchmark_search(
                test_registry,
                query,
            )

            discovered = set(
                result["discovered_tools"]
            )

            passed = expected_tool in discovered

            if passed:
                passed_queries += 1

            print("\nQuery:", query)

            print(
                "Expected tool:",
                expected_tool
            )

            print(
                "Expected tool found:",
                "PASS" if passed else "FAIL"
            )

            print(
                "Average search latency:",
                result["average_latency_ms"],
                "ms"
            )

            query_results.append({

                "query": query,

                "expected_tool": expected_tool,

                "discovered_tools": (
                    result["discovered_tools"]
                ),

                "passed": passed,

                "average_latency_ms": (
                    result["average_latency_ms"]
                ),

                "minimum_latency_ms": (
                    result["minimum_latency_ms"]
                ),

                "maximum_latency_ms": (
                    result["maximum_latency_ms"]
                ),
            })





        total_queries = len(TEST_QUERIES)

        accuracy = (
            passed_queries / total_queries * 100
            if total_queries else 0
        )

        average_latency = (
            sum(
                item["average_latency_ms"]
                for item in query_results
            ) / total_queries
            if total_queries else 0
        )

        print("\nCatalog size:", target_size)

        print(
            f"Discovery accuracy: {accuracy:.2f}%"
        )

        print(
            f"Average search latency: "
            f"{average_latency:.3f} ms"
        )

        all_results.append({

            "catalog_size": target_size,

            "actual_tools": base_tool_count,

            "synthetic_tools": synthetic_count,

            "registry_initialization_seconds": round(
                build_time, 3
            ),

            "discovery_accuracy": round(
                accuracy, 2
            ),

            "average_search_latency_ms": round(
                average_latency, 3
            ),

            "passed_queries": passed_queries,

            "total_queries": total_queries,

            "query_results": query_results,
        })


        del test_registry
        del synthetic_tools
        del combined_tools





    print("\n========================================")
    print(" FINAL SCALABILITY REPORT")
    print("========================================")

    print(
        f"{'Tools':<12}"
        f"{'Accuracy':<15}"
        f"{'Avg Latency (ms)':<20}"
        f"{'Build Time (s)':<15}"
    )

    print("-" * 62)

    for result in all_results:

        print(
            f"{result['catalog_size']:<12}"
            f"{result['discovery_accuracy']:<15.2f}"
            f"{result['average_search_latency_ms']:<20.3f}"
            f"{result['registry_initialization_seconds']:<15.3f}"
        )





    output_path = (
        BASE_DIR / "scalability_results.json"
    )

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            all_results,
            file,
            indent=4,
        )

    print("\nResults saved to:")
    print(output_path)

    print("\nScalability benchmark completed.")






if __name__ == "__main__":

    run_scalability_test()
