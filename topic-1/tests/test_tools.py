"""Deterministic unit tests for the Topic 1 function tools."""

from types import SimpleNamespace
from typing import Any

import pytest

from topic_1_agent.tools import calculate_order_quote, search_catalog


def context(initial_state: dict[str, Any] | None = None) -> Any:
    """Create the minimal ToolContext-shaped object needed by direct tests."""
    return SimpleNamespace(state=initial_state or {})


def test_search_catalog_returns_structured_matches_and_updates_state() -> None:
    tool_context = context()

    result = search_catalog("keyboard", 3, tool_context)

    assert result["status"] == "success"
    assert result["match_count"] == 1
    assert result["matches"][0]["product_id"] == "KB-100"
    assert tool_context.state["catalog_search_count"] == 1


def test_search_catalog_no_match_is_a_successful_empty_search() -> None:
    result = search_catalog("monitor", 3, context())

    assert result == {
        "status": "success",
        "query": "monitor",
        "match_count": 0,
        "matches": [],
    }


@pytest.mark.parametrize("limit", [0, 11])
def test_search_catalog_rejects_invalid_result_limits(limit: int) -> None:
    result = search_catalog("mouse", limit, context())

    assert result["status"] == "error"
    assert result["error"]["code"] == "INVALID_RESULT_LIMIT"


def test_quote_returns_structured_totals_and_updates_state() -> None:
    tool_context = context()

    result = calculate_order_quote("kb-100", 2, "learn10", tool_context)

    assert result["status"] == "success"
    assert result["quote"]["subtotal_usd"] == 159.98
    assert result["quote"]["discount_amount_usd"] == 16.00
    assert result["quote"]["total_usd"] == 143.98
    assert tool_context.state["last_successful_quote"] == result["quote"]


@pytest.mark.parametrize(
    ("product_id", "quantity", "discount", "expected_code"),
    [
        ("NO-999", 1, "NONE", "UNKNOWN_PRODUCT"),
        ("KB-100", 0, "NONE", "INVALID_QUANTITY"),
        ("KB-100", 101, "NONE", "INVALID_QUANTITY"),
        ("KB-100", 1, "SAVE50", "UNSUPPORTED_DISCOUNT"),
    ],
)
def test_quote_returns_recoverable_errors(
    product_id: str,
    quantity: int,
    discount: str,
    expected_code: str,
) -> None:
    tool_context = context({"last_successful_quote": {"preserved": True}})

    result = calculate_order_quote(product_id, quantity, discount, tool_context)

    assert result["status"] == "error"
    assert result["error"]["code"] == expected_code
    assert tool_context.state["last_successful_quote"] == {"preserved": True}

