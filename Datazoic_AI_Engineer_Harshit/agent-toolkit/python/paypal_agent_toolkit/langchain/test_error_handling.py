"""Defines the test error handling behavior for the python/paypal_agent_toolkit/langchain/test_error_handling.py module."""

import time

from paypal_agent_toolkit.langchain.integrated_app import (
    safe_node,
    is_transient_error,
)


def test_transient_error_retry():
    print("\nTEST 1: Transient error retry")

    attempts = {"count": 0}

    def unstable_node(state):
        attempts["count"] += 1

        if attempts["count"] < 3:
            raise TimeoutError("Simulated timeout")

        return {"agent_output": "Success after retry"}

    protected_node = safe_node(
        retries=2,
        retry_transient=True
    )(unstable_node)

    result = protected_node({})

    assert attempts["count"] == 3
    assert result["agent_output"] == "Success after retry"

    print("PASS: Retried twice and succeeded on third attempt")


def test_permanent_error():
    print("\nTEST 2: Permanent error")

    attempts = {"count": 0}

    def failing_node(state):
        attempts["count"] += 1
        raise ValueError("Simulated permanent error")

    protected_node = safe_node(
        retries=2,
        retry_transient=True
    )(failing_node)

    result = protected_node({})

    assert attempts["count"] == 1
    assert "error" in result["agent_output"].lower()

    print("PASS: Permanent error was not retried")


def test_side_effect_operation_no_retry():
    print("\nTEST 3: Side-effect operation protection")

    attempts = {"count": 0}

    @safe_node()
    def payment_node(state):
        attempts["count"] += 1
        raise TimeoutError("Simulated payment timeout")

    result = payment_node({})

    assert attempts["count"] == 1
    assert "check its status" in result["agent_output"].lower()

    print("PASS: Payment-like operation was not retried")
    print("PASS: User was advised to check operation status")


def test_error_classifier():
    print("\nTEST 4: Error classification")

    assert is_transient_error(TimeoutError("Timeout"))
    assert is_transient_error(ConnectionError("Connection lost"))
    assert not is_transient_error(ValueError("Invalid input"))

    print("PASS: Transient and permanent errors classified correctly")


if __name__ == "__main__":
    print("=" * 45)
    print("ERROR HANDLING TEST SUITE")
    print("=" * 45)

    test_transient_error_retry()
    test_permanent_error()
    test_side_effect_operation_no_retry()
    test_error_classifier()

    print("\n" + "=" * 45)
    print("ALL ERROR HANDLING TESTS PASSED")
    print("=" * 45)
