"""Deterministic unit tests for the calculator function tool."""

import pytest

from topic_2_agent.tools import calculate


@pytest.mark.parametrize(
    ("first", "second", "operation", "expected"),
    [
        (10, 5, "add", 15),
        (10, 5, "subtract", 5),
        (10, 5, "multiply", 50),
        (10, 5, "divide", 2),
        (18.5, 7.25, " ADD ", 25.75),
    ],
)
def test_calculate_success(
    first: float,
    second: float,
    operation: str,
    expected: float,
) -> None:
    result = calculate(first, second, operation)

    assert result == {
        "status": "success",
        "operation": operation.strip().lower(),
        "inputs": {"first_number": first, "second_number": second},
        "result": expected,
    }


def test_calculate_returns_structured_division_by_zero_error() -> None:
    result = calculate(10, 0, "divide")

    assert result["status"] == "error"
    assert result["operation"] == "divide"
    assert result["error"]["code"] == "DIVISION_BY_ZERO"


def test_calculate_returns_structured_unsupported_operation_error() -> None:
    result = calculate(7, 3, "power")

    assert result["status"] == "error"
    assert result["operation"] == "power"
    assert result["error"]["code"] == "UNSUPPORTED_OPERATION"

