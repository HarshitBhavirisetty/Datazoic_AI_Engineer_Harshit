"""Defines the test configuration behavior for the python/tests/test_configuration.py module."""

from paypal_agent_toolkit.shared.configuration import Context, Configuration, is_tool_allowed


def test_context_defaults_to_live() -> None:
    context = Context()

    assert context.sandbox is False
    assert context.source == "OPEN-AI"


def test_is_tool_allowed_matches_specific_action() -> None:
    tool = {
        "actions": {
            "invoices": {
                "create": True,
            }
        }
    }
    configuration = Configuration(
        actions={"invoices": {"create": True, "delete": False}}
    )

    assert is_tool_allowed(tool, configuration) is True


def test_is_tool_allowed_rejects_disabled_action() -> None:
    tool = {"actions": {"invoices": {"delete": True}}}
    configuration = Configuration(actions={"invoices": {"delete": False}})

    assert is_tool_allowed(tool, configuration) is False
