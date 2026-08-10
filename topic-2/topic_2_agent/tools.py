"""Deterministic arithmetic tools available to the math assistant."""

def calculate(
    first_number: float,
    second_number: float,
    operation: str,
) -> dict[str, object]:
    """Perform one basic binary arithmetic operation.

    Use this tool whenever the user requests arithmetic involving two numbers.
    The supported operation names are ``add``, ``subtract``, ``multiply``, and
    ``divide``. This function performs deterministic Python arithmetic; the
    model should explain its returned result rather than calculate independently.

    Args:
        first_number: Number on the left side of the requested operation.
        second_number: Number on the right side of the requested operation.
        operation: Arithmetic operation to perform. Accepted values are
            ``add``, ``subtract``, ``multiply``, and ``divide``. Matching is
            case-insensitive and surrounding whitespace is ignored.

    Returns:
        A dictionary with ``status="success"``, normalized operation, both
        inputs, and numeric ``result``. Unsupported operations and division by
        zero return ``status="error"`` with a stable error code and safe message
        so the agent can ask for a supported request.
    """
    normalized_operation = operation.strip().lower()
    inputs = {
        "first_number": first_number,
        "second_number": second_number,
    }

    if normalized_operation == "add":
        result = first_number + second_number
    elif normalized_operation == "subtract":
        result = first_number - second_number
    elif normalized_operation == "multiply":
        result = first_number * second_number
    elif normalized_operation == "divide":
        if second_number == 0:
            return {
                "status": "error",
                "operation": normalized_operation,
                "inputs": inputs,
                "error": {
                    "code": "DIVISION_BY_ZERO",
                    "message": "Division by zero is undefined.",
                },
            }
        result = first_number / second_number
    else:
        return {
            "status": "error",
            "operation": normalized_operation,
            "inputs": inputs,
            "error": {
                "code": "UNSUPPORTED_OPERATION",
                "message": (
                    "Supported operations are add, subtract, multiply, and divide."
                ),
            },
        }

    return {
        "status": "success",
        "operation": normalized_operation,
        "inputs": inputs,
        "result": result,
    }
