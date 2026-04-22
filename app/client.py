"""
client.py
---------
Authenticated Binance Futures Testnet HTTP client.

Wraps raw ``requests`` calls with:
  * HMAC-SHA256 request signing
  * Automatic timestamp injection
  * Retry logic with exponential back-off for transient failures
  * Structured exception hierarchy for clean upstream error handling
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import urllib.parse
from typing import Any, cast

import requests
from dotenv import load_dotenv

from app.logger import get_logger
from app.utils import mask_key

load_dotenv()

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL = "https://testnet.binancefuture.com"

_DEFAULT_TIMEOUT = 10  # seconds
_MAX_RETRIES = 3
_RETRY_BACKOFF_BASE = 1.5  # seconds; multiplied per attempt
_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class BinanceClientError(Exception):
    """Base exception for all client-layer errors."""


class AuthenticationError(BinanceClientError):
    """Raised when API credentials are missing or rejected by Binance."""


class BinanceAPIError(BinanceClientError):
    """Raised when Binance returns a non-2xx HTTP status or error JSON body.

    Attributes:
        status_code: HTTP status code (0 if the response body held the error).
        error_code:  Binance application error code (e.g. -2019).
        message:     Human-readable error description from Binance.
    """

    def __init__(self, message: str, status_code: int = 0, error_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message

    def __str__(self) -> str:  # noqa: D401
        return f"[HTTP {self.status_code}] " f"Binance error {self.error_code}: {self.message}"


class NetworkError(BinanceClientError):
    """Raised on connection/timeout failures after all retries are exhausted."""


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


class BinanceFuturesClient:
    """Thin authenticated wrapper around the Binance Futures Testnet REST API.

    Credentials are read once from environment variables on instantiation so
    the object can be freely passed around without embedding secrets.

    Args:
        api_key:    Overrides ``BINANCE_API_KEY`` env var (testing only).
        api_secret: Overrides ``BINANCE_API_SECRET`` env var (testing only).
        base_url:   Override the default testnet base URL.

    Raises:
        AuthenticationError: If either credential is missing.
    """

    def __init__(
        self, api_key: str | None = None, api_secret: str | None = None, base_url: str = BASE_URL
    ) -> None:
        self._api_key: str = str(api_key or os.getenv("BINANCE_API_KEY", ""))
        self._api_secret: str = str(api_secret or os.getenv("BINANCE_API_SECRET", ""))
        self.base_url = base_url.rstrip("/")

        self._validate_credentials()

        self._session = requests.Session()
        self._session.headers.update(
            {"X-MBX-APIKEY": self._api_key, "Content-Type": "application/x-www-form-urlencoded"}
        )

        log.info(
            "BinanceFuturesClient initialised — key: %s  url: %s",
            mask_key(self._api_key),
            self.base_url,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate_credentials(self) -> None:
        if not self._api_key:
            raise AuthenticationError(
                "BINANCE_API_KEY is not set. " "Add it to your .env file and try again."
            )
        if not self._api_secret:
            raise AuthenticationError(
                "BINANCE_API_SECRET is not set. " "Add it to your .env file and try again."
            )

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Add a HMAC-SHA256 signature and current timestamp to *params*.

        Args:
            params: Query/body parameters (will be mutated in-place).

        Returns:
            The same dict with ``timestamp`` and ``signature`` keys added.
        """
        params["timestamp"] = int(time.time() * 1000)
        query_string = urllib.parse.urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    @staticmethod
    def _raise_for_binance_error(response: requests.Response) -> None:
        """Parse a Binance response and raise :class:`BinanceAPIError` if needed.

        Args:
            response: The HTTP response object.

        Raises:
            BinanceAPIError: On any non-2xx status or error JSON payload.
        """
        if response.ok:
            try:
                body = response.json()
                if isinstance(body, dict) and "code" in body and body["code"] != 200:
                    raise BinanceAPIError(
                        message=body.get("msg", "Unknown error"),
                        status_code=response.status_code,
                        error_code=body["code"],
                    )
            except ValueError:
                pass  # Non-JSON success response
            return

        try:
            body = response.json()
            raise BinanceAPIError(
                message=body.get("msg", response.text),
                status_code=response.status_code,
                error_code=body.get("code", 0),
            )
        except (ValueError, KeyError) as err:
            raise BinanceAPIError(
                message=response.text or f"HTTP {response.status_code}",
                status_code=response.status_code,
            ) from err

    def _request(
        self, method: str, endpoint: str, params: dict[str, Any] | None = None, signed: bool = True
    ) -> Any:
        """Execute an HTTP request with retry logic.

        Args:
            method:   HTTP method (``"GET"``, ``"POST"``, ``"DELETE"``).
            endpoint: API path, e.g. ``"/fapi/v1/order"``.
            params:   Query / body parameters.
            signed:   Whether to append HMAC signature.

        Returns:
            Parsed JSON body.

        Raises:
            BinanceAPIError: On API-level errors.
            NetworkError:    On connection/timeout failure after retries.
        """
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self.base_url}{endpoint}"
        last_exc: Exception = RuntimeError("Unknown error")

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                log.debug(
                    "→ %s %s  attempt=%d  params=%s",
                    method,
                    endpoint,
                    attempt,
                    {k: v for k, v in params.items() if k != "signature"},
                )
                if method == "GET":
                    response = self._session.get(url, params=params, timeout=_DEFAULT_TIMEOUT)
                elif method == "POST":
                    response = self._session.post(url, data=params, timeout=_DEFAULT_TIMEOUT)
                elif method == "DELETE":
                    response = self._session.delete(url, params=params, timeout=_DEFAULT_TIMEOUT)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

                log.debug("← HTTP %d  endpoint=%s", response.status_code, endpoint)

                # Retry on server-side transient errors only
                if response.status_code in _RETRYABLE_STATUS_CODES and attempt < _MAX_RETRIES:
                    wait = _RETRY_BACKOFF_BASE**attempt
                    log.warning(
                        "Transient HTTP %d on %s — retrying in %.1fs (attempt %d/%d)",
                        response.status_code,
                        endpoint,
                        wait,
                        attempt,
                        _MAX_RETRIES,
                    )
                    time.sleep(wait)
                    continue

                self._raise_for_binance_error(response)
                return response.json()

            except BinanceAPIError:
                raise  # propagate immediately — no point retrying business errors
            except requests.exceptions.Timeout as exc:
                last_exc = exc
                wait = _RETRY_BACKOFF_BASE**attempt
                log.warning(
                    "Request timed out (attempt %d/%d) — retrying in %.1fs",
                    attempt,
                    _MAX_RETRIES,
                    wait,
                )
                time.sleep(wait)
            except requests.exceptions.ConnectionError as exc:
                last_exc = exc
                wait = _RETRY_BACKOFF_BASE**attempt
                log.warning(
                    "Connection error (attempt %d/%d) — retrying in %.1fs",
                    attempt,
                    _MAX_RETRIES,
                    wait,
                )
                time.sleep(wait)
            except requests.exceptions.RequestException as exc:
                raise NetworkError(f"Unexpected network error: {exc}") from exc

        raise NetworkError(
            f"Failed to reach Binance after {_MAX_RETRIES} attempts. " f"Last error: {last_exc}"
        )

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_account_balance(self) -> list[dict[str, Any]]:
        """Fetch futures account balance for all assets.

        Returns:
            List of asset balance dicts.
        """
        log.info("Fetching account balance")
        return cast(list[dict[str, Any]], self._request("GET", "/fapi/v2/balance"))

    def place_order(self, **kwargs: Any) -> dict[str, Any]:
        """Place a new futures order.

        Keyword Args:
            symbol (str):         Trading pair symbol.
            side (str):           ``"BUY"`` or ``"SELL"``.
            type (str):           ``"MARKET"`` or ``"LIMIT"``.
            quantity (str):       Order quantity.
            price (str):          Limit price (required for LIMIT orders).
            timeInForce (str):    e.g. ``"GTC"`` (required for LIMIT orders).
            reduceOnly (bool):    Whether this order reduces position only.

        Returns:
            Parsed order response dict.
        """
        log.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s",
            kwargs.get("symbol"),
            kwargs.get("side"),
            kwargs.get("type"),
            kwargs.get("quantity"),
            kwargs.get("price", "N/A"),
        )
        return cast(dict[str, Any], self._request("POST", "/fapi/v1/order", params=dict(kwargs)))

    def cancel_order(self, symbol: str, order_id: int) -> dict[str, Any]:
        """Cancel an existing open order.

        Args:
            symbol:   Trading pair symbol.
            order_id: Binance order ID.

        Returns:
            Parsed cancellation response dict.
        """
        log.info("Cancelling order: symbol=%s order_id=%d", symbol, order_id)
        return cast(dict[str, Any], self._request(
            "DELETE", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}
        ))

    def get_open_orders(self, symbol: str | None = None) -> list[dict[str, Any]]:
        """Fetch all open orders, optionally filtered by symbol.

        Args:
            symbol: Trading pair to filter by, or ``None`` for all symbols.

        Returns:
            List of open order dicts.
        """
        params: dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        log.info("Fetching open orders — symbol=%s", symbol or "ALL")
        return cast(list[dict[str, Any]], self._request("GET", "/fapi/v1/openOrders", params=params))

    def ping(self) -> bool:
        """Test connectivity to the Binance Futures Testnet.

        Returns:
            ``True`` on success.

        Raises:
            NetworkError: If the server cannot be reached.
        """
        self._request("GET", "/fapi/v1/ping", signed=False)
        log.info("Ping successful — testnet is reachable")
        return True
