"""
utils.py
--------
Shared helper utilities: timestamp formatting, pretty-print tables,
coloured terminal output, and response parsing helpers.

Nothing in this module imports from other app modules to keep it a
zero-dependency leaf node in the import graph.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

# ---------------------------------------------------------------------------
# ANSI colour palette
# ---------------------------------------------------------------------------

_RESET = "\033[0m"
_BOLD = "\033[1m"

_GREEN = "\033[92m"
_RED = "\033[91m"
_CYAN = "\033[96m"
_YELLOW = "\033[93m"
_WHITE = "\033[97m"
_GREY = "\033[90m"
_BLUE = "\033[94m"
_MAGENTA = "\033[95m"

_USE_COLOUR = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def _c(text: str, *codes: str) -> str:
    """Wrap *text* in ANSI *codes* when colour output is available."""
    if not _USE_COLOUR:
        return text
    return "".join(codes) + text + _RESET


# ---------------------------------------------------------------------------
# Timestamp helpers
# ---------------------------------------------------------------------------


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def binance_ts_to_iso(ms_timestamp: int) -> str:
    """Convert a Binance millisecond UNIX timestamp to a readable ISO string.

    Args:
        ms_timestamp: Milliseconds since the UNIX epoch.

    Returns:
        Human-readable UTC datetime string.
    """
    dt = datetime.fromtimestamp(ms_timestamp / 1000, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M:%S UTC")


# ---------------------------------------------------------------------------
# Pretty-print helpers
# ---------------------------------------------------------------------------

_BOX_WIDTH = 56  # inner content width


def _hline(char: str = "─") -> str:
    return _c("┌" + char * (_BOX_WIDTH + 2) + "┐", _CYAN)


def _mline(char: str = "─") -> str:
    return _c("├" + char * (_BOX_WIDTH + 2) + "┤", _CYAN)


def _bline(char: str = "─") -> str:
    return _c("└" + char * (_BOX_WIDTH + 2) + "┘", _CYAN)


def _row(label: str, value: str, value_colour: str = _WHITE) -> str:
    label_str = _c(f"{label:<18}", _GREY)
    value_str = _c(str(value), value_colour)
    pipe = _c("│", _CYAN)
    content = f" {label_str}  {value_str}"
    # Pad to fixed box width (strip escape codes for length calc)
    raw_len = len(label) + 2 + len(str(value)) + 2
    padding = max(0, _BOX_WIDTH - raw_len) * " "
    return f"{pipe}{content}{padding} {pipe}"


def print_banner() -> None:
    """Print the PrimeTrade ASCII banner to stdout."""
    lines = [
        "",
        _c(" ██████╗ ██████╗ ██╗███╗   ███╗███████╗", _CYAN + _BOLD),
        _c("██╔══██╗██╔══██╗██║████╗ ████║██╔════╝", _CYAN + _BOLD),
        _c("██████╔╝██████╔╝██║██╔████╔██║█████╗  ", _CYAN + _BOLD),
        _c("██╔═══╝ ██╔══██╗██║██║╚██╔╝██║██╔══╝  ", _CYAN + _BOLD),
        _c("██║     ██║  ██║██║██║ ╚═╝ ██║███████╗", _CYAN + _BOLD),
        _c("╚═╝     ╚═╝  ╚═╝╚═╝╚═╝     ╚═╝╚══════╝", _CYAN + _BOLD),
        _c("          T R A D E  B O T  v1.0.0", _BLUE + _BOLD),
        _c("   Binance Futures Testnet  ·  primetrade.ai", _GREY),
        "",
    ]
    print("\n".join(lines))


def print_request_summary(
    symbol: str, side: str, order_type: str, quantity: Any, price: Any | None = None
) -> None:
    """Print a formatted box summarising the order request.

    Args:
        symbol:     Trading pair.
        side:       BUY / SELL.
        order_type: MARKET / LIMIT.
        quantity:   Order quantity.
        price:      Limit price (``None`` for MARKET orders).
    """
    side_colour = _GREEN if side == "BUY" else _RED
    print()
    print(_hline())
    print(_c("│  📋  ORDER REQUEST SUMMARY" + " " * 30 + "│", _CYAN))
    print(_mline())
    print(_row("Symbol", symbol, _YELLOW))
    print(_row("Side", side, side_colour))
    print(_row("Type", order_type, _MAGENTA))
    print(_row("Quantity", str(quantity), _WHITE))
    if price is not None:
        print(_row("Limit Price", f"${price:,}", _WHITE))
    print(_row("Submitted", utc_now_iso(), _GREY))
    print(_bline())
    print()


def print_order_success(response: dict[str, Any]) -> None:
    """Render a rich success panel from a Binance order response dict.

    Args:
        response: Parsed JSON response from the Binance API.
    """
    side = response.get("side", "")
    side_colour = _GREEN if side == "BUY" else _RED
    status = response.get("status", "UNKNOWN")
    status_colour = _GREEN if status in ("FILLED", "NEW") else _YELLOW

    avg_price = response.get("avgPrice") or response.get("price", "0")
    try:
        avg_price_fmt = f"${float(avg_price):,.4f}" if float(avg_price) > 0 else "Market"
    except (TypeError, ValueError):
        avg_price_fmt = str(avg_price)

    ts_raw = response.get("updateTime") or response.get("time", 0)
    ts_str = binance_ts_to_iso(ts_raw) if ts_raw else utc_now_iso()

    print()
    print(_hline())
    print(_c("│  ✅  ORDER PLACED SUCCESSFULLY" + " " * 26 + "│", _GREEN + _BOLD))
    print(_mline())
    print(_row("Order ID", str(response.get("orderId", "N/A")), _YELLOW))
    print(_row("Symbol", response.get("symbol", "N/A"), _YELLOW))
    print(_row("Side", side, side_colour))
    print(_row("Type", response.get("type", "N/A"), _MAGENTA))
    print(_row("Status", status, status_colour))
    print(_row("Orig Qty", response.get("origQty", "N/A"), _WHITE))
    print(_row("Filled Qty", response.get("executedQty", "0"), _WHITE))
    print(_row("Avg Price", avg_price_fmt, _WHITE))
    print(_row("Time In Force", response.get("timeInForce", "N/A"), _GREY))
    print(_row("Timestamp", ts_str, _GREY))
    print(_bline())
    print()


def print_order_failed(reason: str) -> None:
    """Render a failure panel with the error message.

    Args:
        reason: Human-readable explanation of the failure.
    """
    print()
    print(_hline("═"))
    print(_c("│  ❌  ORDER FAILED" + " " * 39 + "│", _RED + _BOLD))
    print(_mline("═"))
    # Word-wrap long reason strings
    words = reason.split()
    line, lines = "", []
    for word in words:
        if len(line) + len(word) + 1 > _BOX_WIDTH - 2:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    pipe = _c("│", _RED)
    for ln in lines:
        padding = " " * (_BOX_WIDTH - len(ln))
        print(f"{pipe} {_c(ln, _RED)}{padding}  {pipe}")
    print(_bline("═"))
    print()


def print_orders_table(orders: list[dict[str, Any]]) -> None:
    """Render a compact table of open orders.

    Args:
        orders: List of order dicts from the Binance API.
    """
    if not orders:
        print(_c("\n  ℹ  No open orders found.\n", _YELLOW))
        return

    headers = ["Order ID", "Symbol", "Side", "Type", "Qty", "Price", "Status"]
    col_w = [12, 10, 6, 8, 10, 12, 10]

    def fmt_row(cells: list[str], colours: list[str] | None = None) -> str:
        parts = []
        for i, (cell, w) in enumerate(zip(cells, col_w, strict=False)):
            col = colours[i] if colours else _WHITE
            parts.append(_c(str(cell)[:w].ljust(w), col))
        return "  " + "  │  ".join(parts)

    sep = "  " + "──┼──".join("─" * w for w in col_w)

    print()
    print(_c(f"\n  📂  OPEN ORDERS  ·  {len(orders)} found", _CYAN + _BOLD))
    print(_c("  " + "═" * (sum(col_w) + 3 * (len(col_w) - 1) + 2), _CYAN))
    print(fmt_row(headers, [_GREY] * len(headers)))
    print(_c(sep, _GREY))

    for o in orders:
        side = o.get("side", "")
        side_c = _GREEN if side == "BUY" else _RED
        cells = [
            o.get("orderId", ""),
            o.get("symbol", ""),
            side,
            o.get("type", ""),
            o.get("origQty", ""),
            o.get("price", ""),
            o.get("status", ""),
        ]
        colours = [_YELLOW, _YELLOW, side_c, _MAGENTA, _WHITE, _WHITE, _WHITE]
        print(fmt_row(cells, colours))

    print(_c("  " + "═" * (sum(col_w) + 3 * (len(col_w) - 1) + 2), _CYAN))
    print()


def print_balance_table(balances: list[dict[str, Any]]) -> None:
    """Render a table of futures account balances.

    Filters out zero-balance assets unless ``include_zero`` is set.

    Args:
        balances: List of asset balance dicts from the Binance API.
    """
    non_zero = [
        b
        for b in balances
        if float(b.get("balance", 0)) != 0 or float(b.get("availableBalance", 0)) != 0
    ]

    if not non_zero:
        print(_c("\n  ℹ  No non-zero balances found.\n", _YELLOW))
        return

    headers = ["Asset", "Balance", "Available", "Unrealised PnL"]
    col_w = [8, 16, 16, 16]

    def fmt_row(cells: list[str], colours: list[str] | None = None) -> str:
        parts = []
        for i, (cell, w) in enumerate(zip(cells, col_w, strict=False)):
            col = colours[i] if colours else _WHITE
            parts.append(_c(str(cell)[:w].ljust(w), col))
        return "  " + "  │  ".join(parts)

    sep = "  " + "──┼──".join("─" * w for w in col_w)

    print()
    print(_c("\n  💰  ACCOUNT BALANCE  (Futures Testnet)", _CYAN + _BOLD))
    print(_c("  " + "═" * (sum(col_w) + 3 * (len(col_w) - 1) + 2), _CYAN))
    print(fmt_row(headers, [_GREY] * len(headers)))
    print(_c(sep, _GREY))

    for b in non_zero:
        pnl = float(b.get("unrealizedProfit", 0))
        pnl_c = _GREEN if pnl >= 0 else _RED
        cells = [
            b.get("asset", ""),
            b.get("balance", "0"),
            b.get("availableBalance", "0"),
            f"{pnl:+.4f}",
        ]
        colours = [_YELLOW, _WHITE, _WHITE, pnl_c]
        print(fmt_row(cells, colours))

    print(_c("  " + "═" * (sum(col_w) + 3 * (len(col_w) - 1) + 2), _CYAN))
    print()


def print_cancel_success(response: dict[str, Any]) -> None:
    """Render success panel for a cancelled order.

    Args:
        response: Parsed JSON response from the cancel endpoint.
    """
    print()
    print(_hline())
    print(_c("│  🗑   ORDER CANCELLED" + " " * 34 + "│", _YELLOW + _BOLD))
    print(_mline())
    print(_row("Order ID", str(response.get("orderId", "N/A")), _YELLOW))
    print(_row("Symbol", response.get("symbol", "N/A"), _YELLOW))
    print(_row("Status", response.get("status", "N/A"), _WHITE))
    print(_row("Timestamp", utc_now_iso(), _GREY))
    print(_bline())
    print()


def mask_key(key: str, visible: int = 4) -> str:
    """Return a partially-masked API key string for safe log output.

    Args:
        key:     The raw API key.
        visible: Number of characters to show at the start and end.

    Returns:
        String like ``"ABcd...wxYZ"``.
    """
    if len(key) <= visible * 2:
        return "*" * len(key)
    return f"{key[:visible]}{'*' * (len(key) - visible * 2)}{key[-visible:]}"


def safe_json(data: Any) -> str:
    """Serialise *data* to a JSON string, converting Decimal and unknown types.

    Args:
        data: Any JSON-serialisable structure, optionally containing
              :class:`~decimal.Decimal` values.

    Returns:
        Indented JSON string.
    """

    def _default(obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return str(obj)
        raise TypeError(f"Object of type {type(obj)} is not JSON serialisable")

    return json.dumps(data, indent=2, default=_default)
