"""
orders.py
---------
Order service layer — the single entry-point for all trading operations.

This module sits between the CLI layer and the raw HTTP client. It:
  * Validates all inputs (delegating to validators.py)
  * Constructs well-formed Binance API payloads
  * Delegates network calls to :class:`~app.client.BinanceFuturesClient`
  * Translates client-layer exceptions into user-friendly error messages
  * Logs every request and response at the appropriate level

Design philosophy: keep this layer thin and stateless — one public method
per trading action, each returning a plain dict so callers are decoupled from
the HTTP client.
"""

from __future__ import annotations

from typing import Any

from app.client import AuthenticationError, BinanceAPIError, BinanceFuturesClient, NetworkError
from app.logger import get_logger
from app.utils import safe_json
from app.validators import validate_order_id, validate_symbol, validate_trade_inputs

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Binance futures-specific defaults
# ---------------------------------------------------------------------------

_TIME_IN_FORCE_LIMIT = "GTC"  # Good Till Cancelled — standard for limit orders


# ---------------------------------------------------------------------------
# Order Service
# ---------------------------------------------------------------------------


class OrderService:
    """High-level trading operations built on top of :class:`BinanceFuturesClient`.

    Args:
        client: An initialised and authenticated Binance futures client.
    """

    def __init__(self, client: BinanceFuturesClient) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # Place order
    # ------------------------------------------------------------------

    def place_trade(
        self,
        *,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float | str,
        price: float | str | None = None,
    ) -> dict[str, Any]:
        """Validate inputs and place a MARKET or LIMIT futures order.

        Args:
            symbol:     Trading pair (e.g. ``"BTCUSDT"``).
            side:       ``"BUY"`` or ``"SELL"``.
            order_type: ``"MARKET"`` or ``"LIMIT"``.
            quantity:   Number of contracts / coins.
            price:      Limit price — required when *order_type* is ``"LIMIT"``.

        Returns:
            Parsed Binance order response dict on success.

        Raises:
            ValueError: On validation failure (caller should show to user).
            BinanceAPIError: On API-level rejection.
            NetworkError: On connectivity failure.
            AuthenticationError: On credential problems.
        """
        # --- 1. Validate & sanitise inputs --------------------------------
        clean = validate_trade_inputs(
            symbol=symbol, side=side, order_type=order_type, quantity=quantity, price=price
        )

        log.info(
            "Trade request — symbol=%s side=%s type=%s qty=%s price=%s",
            clean["symbol"],
            clean["side"],
            clean["type"],
            clean["quantity"],
            clean["price"] or "N/A",
        )

        # --- 2. Build payload --------------------------------------------
        payload: dict[str, Any] = {
            "symbol": clean["symbol"],
            "side": clean["side"],
            "type": clean["type"],
            "quantity": str(clean["quantity"]),
        }

        if clean["type"] == "LIMIT":
            payload["price"] = str(clean["price"])
            payload["timeInForce"] = _TIME_IN_FORCE_LIMIT

        log.debug("Order payload: %s", safe_json(payload))

        # --- 3. Submit order ---------------------------------------------
        try:
            response = self._client.place_order(**payload)
            log.info(
                "Order placed successfully — id=%s status=%s",
                response.get("orderId"),
                response.get("status"),
            )
            log.debug("Order response: %s", safe_json(response))
            return response

        except BinanceAPIError as exc:
            log.error("Binance API rejected order: %s", exc)
            raise
        except NetworkError as exc:
            log.error("Network failure during order placement: %s", exc)
            raise
        except AuthenticationError as exc:
            log.error("Authentication failure: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Cancel order
    # ------------------------------------------------------------------

    def cancel_order(self, symbol: str, order_id: int | str) -> dict[str, Any]:
        """Cancel an open futures order.

        Args:
            symbol:   Trading pair symbol.
            order_id: Binance order ID to cancel.

        Returns:
            Parsed cancellation response dict.

        Raises:
            ValueError: On invalid inputs.
            BinanceAPIError: If the order cannot be cancelled.
        """
        clean_symbol = validate_symbol(symbol)
        clean_order_id = validate_order_id(order_id)

        log.info("Cancel request — symbol=%s order_id=%d", clean_symbol, clean_order_id)

        try:
            response = self._client.cancel_order(clean_symbol, clean_order_id)
            log.info(
                "Order cancelled — id=%s status=%s", response.get("orderId"), response.get("status")
            )
            log.debug("Cancel response: %s", safe_json(response))
            return response

        except BinanceAPIError as exc:
            log.error("Failed to cancel order: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Open orders
    # ------------------------------------------------------------------

    def get_open_orders(self, symbol: str | None = None) -> list[dict[str, Any]]:
        """Retrieve open futures orders for a symbol or all symbols.

        Args:
            symbol: Optional trading pair filter.

        Returns:
            List of open order dicts.
        """
        clean_symbol: str | None = None
        if symbol:
            clean_symbol = validate_symbol(symbol)

        log.info("Fetching open orders — symbol=%s", clean_symbol or "ALL")

        try:
            orders = self._client.get_open_orders(clean_symbol)
            log.info("Retrieved %d open order(s)", len(orders))
            return orders

        except BinanceAPIError as exc:
            log.error("Failed to retrieve open orders: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Account balance
    # ------------------------------------------------------------------

    def get_balance(self) -> list[dict[str, Any]]:
        """Retrieve the futures account balance.

        Returns:
            List of asset balance dicts.
        """
        log.info("Fetching account balance")

        try:
            balances = self._client.get_account_balance()
            log.info("Balance retrieved — %d asset(s) found", len(balances))
            return balances

        except BinanceAPIError as exc:
            log.error("Failed to retrieve balance: %s", exc)
            raise


# ---------------------------------------------------------------------------
# Convenience factory
# ---------------------------------------------------------------------------


def create_order_service() -> OrderService:
    """Instantiate an :class:`OrderService` with a live Binance client.

    Credentials are loaded from environment variables via
    :class:`~app.client.BinanceFuturesClient`.

    Returns:
        Ready-to-use :class:`OrderService` instance.

    Raises:
        AuthenticationError: If credentials are not configured.
    """
    client = BinanceFuturesClient()
    return OrderService(client)
