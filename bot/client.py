"""
Low-level Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamping and recvWindow
  - HTTP error → BinanceAPIError translation
  - Structured logging of every request / response / error
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000          # ms
DEFAULT_TIMEOUT = 10        # seconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error payload."""

    def __init__(self, code: int, message: str, http_status: int | None = None):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(f"[{code}] {message}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API.

    Parameters
    ----------
    api_key:    Your testnet API key.
    api_secret: Your testnet API secret.
    base_url:   Override the default testnet URL (useful for tests).
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        """Append HMAC-SHA256 signature to params dict (in-place + returned)."""
        query = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _timestamp(self) -> dict:
        """Return dict with current server-compatible timestamp and recvWindow."""
        return {
            "timestamp": int(time.time() * 1000),
            "recvWindow": RECV_WINDOW,
        }

    def _handle_response(self, response: requests.Response) -> Any:
        """Parse JSON response; raise BinanceAPIError on errors."""
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise BinanceAPIError(-1, "Non-JSON response from Binance.", response.status_code)

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error(
                "API error | HTTP %s | code=%s | msg=%s",
                response.status_code,
                data.get("code"),
                data.get("msg"),
            )
            raise BinanceAPIError(
                code=data["code"],
                message=data.get("msg", "Unknown error"),
                http_status=response.status_code,
            )

        # Some endpoints return plain 200 with no 'code' key — that's fine
        if not response.ok:
            raise BinanceAPIError(-1, response.text, response.status_code)

        return data

    def _post(self, path: str, params: dict) -> Any:
        """Signed POST request."""
        params.update(self._timestamp())
        self._sign(params)
        url = f"{self._base_url}{path}"
        logger.debug("POST %s | params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            resp = self._session.post(url, data=params, timeout=DEFAULT_TIMEOUT)
        except requests.Timeout:
            logger.error("Request timed out: POST %s", url)
            raise
        except requests.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise
        logger.debug("Response %s | body=%s", resp.status_code, resp.text[:500])
        return self._handle_response(resp)

    def _get(self, path: str, params: dict | None = None) -> Any:
        """Signed GET request."""
        p = params or {}
        p.update(self._timestamp())
        self._sign(p)
        url = f"{self._base_url}{path}"
        logger.debug("GET %s | params=%s", url, {k: v for k, v in p.items() if k != "signature"})
        try:
            resp = self._session.get(url, params=p, timeout=DEFAULT_TIMEOUT)
        except requests.Timeout:
            logger.error("Request timed out: GET %s", url)
            raise
        except requests.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise
        logger.debug("Response %s | body=%s", resp.status_code, resp.text[:500])
        return self._handle_response(resp)

    # ── Public API methods ────────────────────────────────────────────────────

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
    ) -> dict:
        """Place a MARKET order."""
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": str(quantity),
        }
        logger.info(
            "Placing MARKET order | symbol=%s side=%s qty=%s",
            symbol, side, quantity,
        )
        return self._post("/fapi/v1/order", params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        time_in_force: str = "GTC",
    ) -> dict:
        """Place a LIMIT order (default GTC)."""
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": str(quantity),
            "price": str(price),
            "timeInForce": time_in_force,
        }
        logger.info(
            "Placing LIMIT order | symbol=%s side=%s qty=%s price=%s tif=%s",
            symbol, side, quantity, price, time_in_force,
        )
        return self._post("/fapi/v1/order", params)

    def place_stop_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        stop_price: Decimal,
    ) -> dict:
        """Place a STOP_MARKET order (bonus order type)."""
        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP_MARKET",
            "quantity": str(quantity),
            "stopPrice": str(stop_price),
        }
        logger.info(
            "Placing STOP_MARKET order | symbol=%s side=%s qty=%s stopPrice=%s",
            symbol, side, quantity, stop_price,
        )
        return self._post("/fapi/v1/order", params)

    def get_account_info(self) -> dict:
        """Fetch USDT-M futures account info (balance, positions, etc.)."""
        logger.info("Fetching account info")
        return self._get("/fapi/v2/account")

    def get_open_orders(self, symbol: str | None = None) -> list:
        """Fetch all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        logger.info("Fetching open orders | symbol=%s", symbol or "ALL")
        return self._get("/fapi/v1/openOrders", params)
