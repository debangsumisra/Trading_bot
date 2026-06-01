"""
Input validators for CLI arguments.
All functions raise ValueError with a descriptive message on failure.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """Symbol must be a non-empty alphabetic string (e.g. BTCUSDT)."""
    s = symbol.strip().upper()
    if not s:
        raise ValueError("Symbol must not be empty.")
    if not s.isalpha():
        raise ValueError(
            f"Symbol '{s}' must contain only letters (e.g. BTCUSDT)."
        )
    return s


def validate_side(side: str) -> str:
    """Side must be BUY or SELL (case-insensitive)."""
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(
            f"Side '{side}' is invalid. Choose from: {', '.join(VALID_SIDES)}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    """Order type must be MARKET, LIMIT, or STOP_MARKET (case-insensitive)."""
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{order_type}' is invalid. "
            f"Choose from: {', '.join(VALID_ORDER_TYPES)}."
        )
    return t


def validate_quantity(quantity: str | float) -> Decimal:
    """Quantity must be a positive number."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero (got {qty}).")
    return qty


def validate_price(price: str | float | None, order_type: str) -> Decimal | None:
    """
    Price is required for LIMIT and STOP_MARKET orders.
    Must be a positive number.
    """
    if order_type in ("LIMIT", "STOP_MARKET"):
        if price is None:
            raise ValueError(
                f"Price is required for {order_type} orders (--price <value>)."
            )
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValueError(f"Price '{price}' is not a valid number.")
        if p <= 0:
            raise ValueError(f"Price must be greater than zero (got {p}).")
        return p
    # MARKET orders: ignore price even if provided
    return None


def validate_stop_price(
    stop_price: str | float | None, order_type: str
) -> Decimal | None:
    """Stop price is required for STOP_MARKET orders."""
    if order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError(
                "Stop price is required for STOP_MARKET orders (--stop-price <value>)."
            )
        try:
            sp = Decimal(str(stop_price))
        except InvalidOperation:
            raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
        if sp <= 0:
            raise ValueError(f"Stop price must be greater than zero (got {sp}).")
        return sp
    return None
