#!/usr/bin/env python3
"""
Binance Futures Testnet Trading Bot — CLI Entry Point

Usage examples:
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 80000
  python cli.py place --symbol ETHUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 2000
  python cli.py account
  python cli.py open-orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# ── Allow `python cli.py` from the project root ──────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient
from bot.orders import place_order

logger = setup_logging()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_credentials() -> tuple[str, str]:
    """
    Read API key/secret from environment variables.
    Raises SystemExit with a clear message if missing.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n  ✗ Missing credentials.\n"
            "  Set environment variables before running:\n\n"
            "      export BINANCE_API_KEY='your_key'\n"
            "      export BINANCE_API_SECRET='your_secret'\n"
        )
        sys.exit(1)
    return api_key, api_secret


# ── Sub-command handlers ──────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the `place` sub-command."""
    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.time_in_force,
    )
    return 0 if result is not None else 1


def cmd_account(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the `account` sub-command."""
    logger.info("Running account info command")
    try:
        info = client.get_account_info()
    except Exception as exc:
        logger.exception("Failed to fetch account info")
        print(f"\n  ✗ Error: {exc}\n")
        return 1

    print("\n  ── Account Info ──────────────────────────────────────────")
    print(f"  Total Wallet Balance : {info.get('totalWalletBalance', 'N/A')} USDT")
    print(f"  Available Balance    : {info.get('availableBalance', 'N/A')} USDT")
    print(f"  Unrealized PnL       : {info.get('totalUnrealizedProfit', 'N/A')} USDT")
    print(f"  Can Trade            : {info.get('canTrade', 'N/A')}")

    assets = [a for a in info.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if assets:
        print("\n  Non-zero asset balances:")
        for a in assets:
            print(f"    {a['asset']:<8} wallet={a['walletBalance']}  available={a['availableBalance']}")
    print()
    return 0


def cmd_open_orders(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the `open-orders` sub-command."""
    symbol = args.symbol if args.symbol else None
    logger.info("Running open-orders command | symbol=%s", symbol or "ALL")
    try:
        orders = client.get_open_orders(symbol)
    except Exception as exc:
        logger.exception("Failed to fetch open orders")
        print(f"\n  ✗ Error: {exc}\n")
        return 1

    if not orders:
        print(f"\n  No open orders{f' for {symbol}' if symbol else ''}.\n")
        return 0

    print(f"\n  ── Open Orders ({len(orders)}) ─────────────────────────────────")
    for o in orders:
        print(
            f"  [{o.get('orderId')}] {o.get('symbol')} {o.get('side')} "
            f"{o.get('type')} qty={o.get('origQty')} price={o.get('price')} "
            f"status={o.get('status')}"
        )
    print()
    return 0


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="Override the Binance Futures base URL.",
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    # ── place ─────────────────────────────────────────────────────────────────
    place_p = sub.add_parser("place", help="Place a new order.")
    place_p.add_argument(
        "--symbol", "-s", required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    place_p.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    place_p.add_argument(
        "--type", "-t", dest="type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        help="Order type: MARKET, LIMIT, or STOP_MARKET",
    )
    place_p.add_argument(
        "--quantity", "-q", required=True, type=float,
        help="Order quantity (base asset)",
    )
    place_p.add_argument(
        "--price", "-p", type=float, default=None,
        help="Limit price (required for LIMIT orders)",
    )
    place_p.add_argument(
        "--stop-price", type=float, default=None,
        dest="stop_price",
        help="Stop price (required for STOP_MARKET orders)",
    )
    place_p.add_argument(
        "--time-in-force", default="GTC",
        choices=["GTC", "IOC", "FOK"],
        dest="time_in_force",
        help="Time in force for LIMIT orders (default: GTC)",
    )

    # ── account ───────────────────────────────────────────────────────────────
    sub.add_parser("account", help="Show account balance and info.")

    # ── open-orders ───────────────────────────────────────────────────────────
    oo_p = sub.add_parser("open-orders", help="List open orders.")
    oo_p.add_argument(
        "--symbol", "-s", default=None,
        help="Filter by symbol (optional)",
    )

    return parser


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    api_key, api_secret = _load_credentials()
    client = BinanceFuturesClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=args.base_url,
    )

    handlers = {
        "place": cmd_place,
        "account": cmd_account,
        "open-orders": cmd_open_orders,
    }

    handler = handlers.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    sys.exit(handler(args, client))


if __name__ == "__main__":
    main()
