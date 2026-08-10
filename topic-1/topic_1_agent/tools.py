"""Deterministic store tools used to study Google ADK function tools."""

from typing import Any

from google.adk.tools import ToolContext


# Local data keeps the example deterministic and lets us focus on ADK concepts.
CATALOG: dict[str, dict[str, Any]] = {
    "KB-100": {
        "name": "Mechanical Keyboard",
        "category": "keyboards",
        "price_usd": 79.99,
    },
    "MS-200": {
        "name": "Wireless Mouse",
        "category": "mice",
        "price_usd": 34.50,
    },
    "HD-300": {
        "name": "USB-C Headset",
        "category": "audio",
        "price_usd": 49.00,
    },
}

DISCOUNTS: dict[str, float] = {
    "NONE": 0.0,
    "LEARN10": 0.10,
}


def search_catalog(
    query: str,
    max_results: int,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Search the sample catalog by product ID, name, or category.

    Use this tool when the user wants to discover products or resolve a product
    name to the exact product ID required by the quote tool. Searches are
    case-insensitive and use a deterministic in-memory catalog.

    Args:
        query: Product ID, full or partial product name, or category to find.
        max_results: Maximum number of matches to return; must be from 1 to 10.
        tool_context: ADK-provided runtime context. This parameter is injected
            by ADK and is not included in the schema shown to the model. The
            tool uses its state mapping to increment ``catalog_search_count``.

    Returns:
        A dictionary with ``status`` and ``matches``. Successful matches contain
        product IDs, names, categories, and USD prices. Validation failures use
        ``status="error"`` and include an ``error`` object with a stable code
        and a safe message that the agent can explain to the user.
    """
    search_count = int(tool_context.state.get("catalog_search_count", 0)) + 1
    tool_context.state["catalog_search_count"] = search_count

    normalized_query = query.strip().lower()
    if not normalized_query:
        return _error_result("EMPTY_QUERY", "The catalog search query cannot be empty.")
    if not 1 <= max_results <= 10:
        return _error_result(
            "INVALID_RESULT_LIMIT",
            "max_results must be between 1 and 10.",
        )

    matches: list[dict[str, Any]] = []
    for product_id, product in CATALOG.items():
        searchable_text = " ".join(
            (product_id, str(product["name"]), str(product["category"]))
        ).lower()
        if normalized_query in searchable_text:
            matches.append({"product_id": product_id, **product})

    limited_matches = matches[:max_results]
    return {
        "status": "success",
        "query": query,
        "match_count": len(limited_matches),
        "matches": limited_matches,
    }


def calculate_order_quote(
    product_id: str,
    quantity: int,
    discount_code: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Calculate a structured price quote for one catalog product.

    Use this tool only after an exact product ID is known. The function handles
    expected business errors by returning structured error data rather than
    raising an exception, allowing the LLM to give the user a helpful response.

    Args:
        product_id: Exact catalog identifier, such as ``KB-100``.
        quantity: Number of units to quote; must be from 1 to 100.
        discount_code: Discount to apply. Use ``NONE`` when the user supplied
            no code; the sample valid promotional code is ``LEARN10``.
        tool_context: ADK-provided runtime context, injected automatically and
            hidden from the model-facing input schema. On success, the tool
            stores the returned quote in ``state["last_successful_quote"]``.

    Returns:
        A dictionary with ``status="success"`` and a nested ``quote`` containing
        the product, quantity, subtotal, discount, and total in USD. Expected
        failures return ``status="error"`` plus a stable error code and safe
        message; they do not overwrite the last successful quote in state.
    """
    normalized_product_id = product_id.strip().upper()
    normalized_discount = discount_code.strip().upper()

    product = CATALOG.get(normalized_product_id)
    if product is None:
        return _error_result(
            "UNKNOWN_PRODUCT",
            f"No product exists with ID '{normalized_product_id}'.",
        )
    if not 1 <= quantity <= 100:
        return _error_result(
            "INVALID_QUANTITY",
            "quantity must be between 1 and 100.",
        )
    if normalized_discount not in DISCOUNTS:
        return _error_result(
            "UNSUPPORTED_DISCOUNT",
            f"Discount code '{normalized_discount}' is not supported.",
        )

    unit_price = float(product["price_usd"])
    subtotal = round(unit_price * quantity, 2)
    discount_rate = DISCOUNTS[normalized_discount]
    discount_amount = round(subtotal * discount_rate, 2)
    total = round(subtotal - discount_amount, 2)
    quote = {
        "product_id": normalized_product_id,
        "product_name": product["name"],
        "quantity": quantity,
        "unit_price_usd": unit_price,
        "subtotal_usd": subtotal,
        "discount_code": normalized_discount,
        "discount_amount_usd": discount_amount,
        "total_usd": total,
    }
    tool_context.state["last_successful_quote"] = quote
    return {"status": "success", "quote": quote}


def _error_result(code: str, message: str) -> dict[str, Any]:
    """Return the common recoverable-error shape used by both public tools."""
    return {
        "status": "error",
        "error": {"code": code, "message": message},
    }

