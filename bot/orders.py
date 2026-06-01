"""
High-level order placement functions.

This layer sits between the raw client and the CLI:
  - calls the right client method based on order_type
  - formats and prints the order summary + API response
  - translates domain-level errors into clean messages
"""

from __future__ import annotations

import logging
from decimal import Decimal

from .client import BinanceFuturesClient, BinanceAPIError
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")


def _print_separator(char: str = "─", width: int = 60) -> None:
    print(char * width)


def _print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Decimal | None = None,
    stop_price: Decimal | None = None,
) -> None:
    _print_separator()
    print("  ORDER REQUEST SUMMARY")
    _print_separator()
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    _print_separator()


def _print_response(response: dict) -> None:
    print("  ORDER RESPONSE")
    _print_separator()
    fields = [
        ("Order ID",      "orderId"),
        ("Client Ord.ID", "clientOrderId"),
        ("Symbol",        "symbol"),
        ("Side",          "side"),
        ("Type",          "type"),
        ("Status",        "status"),
        ("Orig. Qty",     "origQty"),
        ("Executed Qty",  "executedQty"),
        ("Avg Price",     "avgPrice"),
        ("Price",         "price"),
        ("Stop Price",    "stopPrice"),
        ("Time In Force", "timeInForce"),
        ("Update Time",   "updateTime"),
    ]
    for label, key in fields:
        value = response.get(key)
        if value not in (None, "", "0", "0.00000000", "0.0"):
            print(f"  {label:<14}: {value}")
    _print_separator()


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
    time_in_force: str = "GTC",
) -> dict | None:
    """
    Validate inputs, place the order, and print a formatted summary.

    Returns the raw API response dict on success, or None on failure.
    """

    # ── Validate all inputs first ────────────────────────────────────────────
    try:
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        qty = validate_quantity(quantity)
        prc = validate_price(price, order_type)
        stp = validate_stop_price(stop_price, order_type)
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n  ✗ Validation Error: {exc}\n")
        return None

    # ── Print request summary ────────────────────────────────────────────────
    print()
    _print_request_summary(symbol, side, order_type, qty, prc, stp)

    # ── Dispatch to client ───────────────────────────────────────────────────
    try:
        if order_type == "MARKET":
            response = client.place_market_order(symbol, side, qty)
        elif order_type == "LIMIT":
            response = client.place_limit_order(symbol, side, qty, prc, time_in_force)
        elif order_type == "STOP_MARKET":
            response = client.place_stop_market_order(symbol, side, qty, stp)
        else:
            raise ValueError(f"Unsupported order type: {order_type}")
    except BinanceAPIError as exc:
        logger.error(
            "Binance API error | code=%s msg=%s", exc.code, exc.message
        )
        print(f"\n  ✗ Binance API Error [{exc.code}]: {exc.message}\n")
        return None
    except Exception as exc:
        logger.exception("Unexpected error while placing order")
        print(f"\n  ✗ Unexpected Error: {exc}\n")
        return None

    # ── Print response ───────────────────────────────────────────────────────
    logger.info("Order placed successfully | orderId=%s status=%s",
                response.get("orderId"), response.get("status"))
    _print_response(response)
    print(f"  ✓ Order placed successfully!\n")
    return response
