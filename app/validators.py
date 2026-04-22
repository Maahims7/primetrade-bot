"""
validators.py
-------------
Pure, side-effect-free validation helpers for all user-supplied inputs.

Every public function raises :class:`ValueError` with a human-readable
message on invalid input so that callers can catch a single exception type
and surface a clean error to the user.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from app.logger import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Allowed value sets
# ---------------------------------------------------------------------------

VALID_SIDES: frozenset[str] = frozenset({"BUY", "SELL"})
VALID_ORDER_TYPES: frozenset[str] = frozenset({"MARKET", "LIMIT"})

# Minimum notional / qty guard-rails (Binance Futures Testnet defaults)
MIN_QUANTITY = Decimal("0.000001")
MAX_QUANTITY = Decimal("1000000")
MIN_PRICE = Decimal("0.01")


# ---------------------------------------------------------------------------
# Individual validators
# ---------------------------------------------------------------------------


def validate_symbol(symbol: str) -> str:
    """Normalise and validate a trading-pair symbol.

    Args:
        symbol: Raw symbol string from the user (e.g. ``"btcusdt"``).

    Returns:
        Upper-cased symbol string.

    Raises:
        ValueError: If the symbol is empty or contains illegal characters.
    """
    if not symbol or not symbol.strip():
        raise ValueError("Symbol cannot be empty.")

    cleaned = symbol.strip().upper()

    if not cleaned.isalnum():
        raise ValueError(
            f"Symbol '{cleaned}' contains invalid characters. "
            "Use alphanumeric values only (e.g. BTCUSDT)."
        )

    if len(cleaned) < 4 or len(cleaned) > 12:
        raise ValueError(
            f"Symbol '{cleaned}' has an unusual length ({len(cleaned)} chars). "
            "Expected between 4 and 12 alphanumeric characters."
        )

    log.debug("Symbol validated: %s", cleaned)
    return cleaned


def validate_side(side: str) -> str:
    """Validate and normalise the order side.

    Args:
        side: ``"BUY"`` or ``"SELL"`` (case-insensitive).

    Returns:
        Upper-cased side string.

    Raises:
        ValueError: If the side is not BUY or SELL.
    """
    cleaned = side.strip().upper()
    if cleaned not in VALID_SIDES:
        raise ValueError(f"Invalid side '{cleaned}'. Allowed values: {sorted(VALID_SIDES)}.")
    log.debug("Side validated: %s", cleaned)
    return cleaned


def validate_order_type(order_type: str) -> str:
    """Validate and normalise the order type.

    Args:
        order_type: ``"MARKET"`` or ``"LIMIT"`` (case-insensitive).

    Returns:
        Upper-cased order type string.

    Raises:
        ValueError: If the type is not MARKET or LIMIT.
    """
    cleaned = order_type.strip().upper()
    if cleaned not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{cleaned}'. " f"Allowed values: {sorted(VALID_ORDER_TYPES)}."
        )
    log.debug("Order type validated: %s", cleaned)
    return cleaned


def validate_quantity(quantity: float | str) -> Decimal:
    """Validate the order quantity.

    Args:
        quantity: Numeric quantity supplied by the user.

    Returns:
        Validated :class:`~decimal.Decimal` quantity.

    Raises:
        ValueError: If the quantity is non-positive, non-numeric, or out of range.
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation as err:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.") from err

    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0. Received: {qty}.")
    if qty < MIN_QUANTITY:
        raise ValueError(f"Quantity {qty} is below the minimum allowed value of {MIN_QUANTITY}.")
    if qty > MAX_QUANTITY:
        raise ValueError(f"Quantity {qty} exceeds the maximum allowed value of {MAX_QUANTITY}.")

    log.debug("Quantity validated: %s", qty)
    return qty


def validate_price(price: float | str | None, order_type: str) -> Decimal | None:
    """Validate the limit price, enforcing it is required for LIMIT orders.

    Args:
        price:      Numeric price or ``None``.
        order_type: Normalised order type (``"MARKET"`` or ``"LIMIT"``).

    Returns:
        Validated :class:`~decimal.Decimal` price, or ``None`` for MARKET orders.

    Raises:
        ValueError: If price is missing for a LIMIT order, or is non-positive.
    """
    if order_type == "LIMIT":
        if price is None:
            raise ValueError("A --price is required for LIMIT orders. " "Example: --price 65000")
        try:
            p = Decimal(str(price))
        except InvalidOperation as err:
            raise ValueError(f"Price '{price}' is not a valid number.") from err

        if p <= 0:
            raise ValueError(f"Price must be greater than 0. Received: {p}.")
        if p < MIN_PRICE:
            raise ValueError(f"Price {p} is below the minimum allowed value of {MIN_PRICE}.")

        log.debug("Price validated: %s", p)
        return p

    # MARKET order — price is irrelevant
    if price is not None:
        log.warning("Price %s supplied for a MARKET order — it will be ignored.", price)
    return None


def validate_order_id(order_id: int | str) -> int:
    """Validate a Binance order ID.

    Args:
        order_id: Raw order ID supplied by the user.

    Returns:
        Integer order ID.

    Raises:
        ValueError: If the order ID is not a positive integer.
    """
    try:
        oid = int(order_id)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Order ID '{order_id}' is not a valid integer.") from err
    if oid <= 0:
        raise ValueError(f"Order ID must be a positive integer. Received: {oid}.")
    log.debug("Order ID validated: %d", oid)
    return oid


# ---------------------------------------------------------------------------
# Composite validator used by the order service
# ---------------------------------------------------------------------------


def validate_trade_inputs(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
) -> dict[str, Any]:
    """Run all trade-input validators in sequence and return cleaned values.

    Args:
        symbol:     Trading-pair symbol.
        side:       Order side.
        order_type: Order type.
        quantity:   Order quantity.
        price:      Limit price (required for LIMIT orders).

    Returns:
        Dictionary with keys ``symbol``, ``side``, ``type``, ``quantity``,
        and ``price`` containing the sanitised, type-coerced values.

    Raises:
        ValueError: On the first validation failure encountered.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "type": clean_type,
        "quantity": clean_qty,
        "price": clean_price,
    }
