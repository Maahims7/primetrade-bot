"""
cli.py
------
Command-line interface for PrimeTrade Bot.

Subcommands
-----------
  trade   — Place a new futures order (MARKET or LIMIT).
  cancel  — Cancel an existing open order by ID.
  orders  — List open orders for a symbol.
  balance — Display the futures account balance.
  ping    — Verify connectivity to the Binance Testnet.

All subcommands share a top-level --verbose flag that enables DEBUG-level
console output.  By default only INFO+ messages reach stdout.

Usage examples
--------------
  python main.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  python main.py trade --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 2500
  python main.py cancel --symbol BTCUSDT --order-id 123456789
  python main.py orders --symbol BTCUSDT
  python main.py balance
  python main.py ping
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Callable

from app.client import AuthenticationError, BinanceAPIError, NetworkError
from app.logger import get_logger
from app.orders import create_order_service
from app.utils import (
    print_balance_table,
    print_banner,
    print_cancel_success,
    print_order_failed,
    print_order_success,
    print_orders_table,
    print_request_summary,
)

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Argument parser construction
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    """Construct and return the full argument parser tree."""

    parser = argparse.ArgumentParser(
        prog="primetrade",
        description=(
            "PrimeTrade Bot — Binance Futures Testnet CLI\n"
            "─────────────────────────────────────────────\n"
            "Simulate professional crypto futures trading from your terminal."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01\n"
            "  python main.py trade --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 2500\n"
            "  python main.py cancel --symbol BTCUSDT --order-id 12345\n"
            "  python main.py orders --symbol BTCUSDT\n"
            "  python main.py balance\n"
            "  python main.py ping\n"
        ),
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        default=False,
        help="Enable DEBUG-level console output.",
    )
    parser.add_argument(
        "--no-banner", action="store_true", default=False, help="Suppress the ASCII banner."
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    # ------------------------------------------------------------------ trade
    trade_parser = subparsers.add_parser(
        "trade",
        help="Place a new futures order.",
        description="Place a MARKET or LIMIT futures order on Binance Testnet.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01\n"
            "  python main.py trade --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000\n"
        ),
    )
    trade_parser.add_argument(
        "--symbol",
        required=True,
        type=str,
        metavar="SYMBOL",
        help="Trading pair symbol (e.g. BTCUSDT, ETHUSDT).",
    )
    trade_parser.add_argument(
        "--side",
        required=True,
        type=str,
        choices=["BUY", "SELL"],
        metavar="SIDE",
        help="Order side: BUY or SELL.",
    )
    trade_parser.add_argument(
        "--type",
        required=True,
        type=str,
        choices=["MARKET", "LIMIT"],
        dest="order_type",
        metavar="TYPE",
        help="Order type: MARKET or LIMIT.",
    )
    trade_parser.add_argument(
        "--quantity",
        required=True,
        type=float,
        metavar="QTY",
        help="Order quantity (e.g. 0.01 for 0.01 BTC).",
    )
    trade_parser.add_argument(
        "--price",
        required=False,
        type=float,
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders, ignored for MARKET).",
    )

    # ----------------------------------------------------------------- cancel
    cancel_parser = subparsers.add_parser(
        "cancel",
        help="Cancel an existing open order.",
        description="Cancel an open futures order by Binance order ID.",
    )
    cancel_parser.add_argument(
        "--symbol",
        required=True,
        type=str,
        metavar="SYMBOL",
        help="Trading pair symbol of the order to cancel.",
    )
    cancel_parser.add_argument(
        "--order-id",
        required=True,
        type=int,
        dest="order_id",
        metavar="ORDER_ID",
        help="Binance order ID to cancel.",
    )

    # ----------------------------------------------------------------- orders
    orders_parser = subparsers.add_parser(
        "orders",
        help="List open orders.",
        description="Display all open futures orders, optionally filtered by symbol.",
    )
    orders_parser.add_argument(
        "--symbol",
        required=False,
        type=str,
        default=None,
        metavar="SYMBOL",
        help="Filter open orders by symbol (omit for all symbols).",
    )

    # ---------------------------------------------------------------- balance
    subparsers.add_parser(
        "balance",
        help="Display account balance.",
        description="Show the current Binance Futures Testnet account balance.",
    )

    # ------------------------------------------------------------------- ping
    subparsers.add_parser(
        "ping",
        help="Test Binance Testnet connectivity.",
        description="Send a ping to the Binance Futures Testnet to verify connectivity.",
    )

    return parser


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------


def _handle_trade(args: argparse.Namespace) -> int:
    """Execute the ``trade`` subcommand.

    Returns:
        Exit code (0 success, 1 failure).
    """
    print_request_summary(
        symbol=args.symbol.upper(),
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
    )

    try:
        service = create_order_service()
        response = service.place_trade(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
        print_order_success(response)
        return 0

    except ValueError as exc:
        log.warning("Validation error: %s", exc)
        print_order_failed(f"Validation Error: {exc}")
        return 1

    except AuthenticationError as exc:
        log.error("Authentication failed: %s", exc)
        print_order_failed(
            f"Authentication Error: {exc}\n"
            "Please check your BINANCE_API_KEY and BINANCE_API_SECRET in .env"
        )
        return 1

    except BinanceAPIError as exc:
        log.error("Binance rejected the order: %s", exc)
        print_order_failed(str(exc))
        return 1

    except NetworkError as exc:
        log.error("Network failure: %s", exc)
        print_order_failed(
            f"Network Error: {exc}\n" "Check your internet connection and try again."
        )
        return 1

    except Exception as exc:  # noqa: BLE001
        log.exception("Unexpected error during trade: %s", exc)
        print_order_failed(f"Unexpected error: {exc}")
        return 1


def _handle_cancel(args: argparse.Namespace) -> int:
    """Execute the ``cancel`` subcommand."""
    try:
        service = create_order_service()
        response = service.cancel_order(symbol=args.symbol, order_id=args.order_id)
        print_cancel_success(response)
        return 0

    except ValueError as exc:
        log.warning("Validation error: %s", exc)
        print_order_failed(f"Validation Error: {exc}")
        return 1

    except BinanceAPIError as exc:
        log.error("Binance rejected cancellation: %s", exc)
        print_order_failed(str(exc))
        return 1

    except (NetworkError, AuthenticationError) as exc:
        log.error("Error cancelling order: %s", exc)
        print_order_failed(str(exc))
        return 1

    except Exception as exc:  # noqa: BLE001
        log.exception("Unexpected error during cancel: %s", exc)
        print_order_failed(f"Unexpected error: {exc}")
        return 1


def _handle_orders(args: argparse.Namespace) -> int:
    """Execute the ``orders`` subcommand."""
    try:
        service = create_order_service()
        orders = service.get_open_orders(symbol=args.symbol)
        print_orders_table(orders)
        return 0

    except (BinanceAPIError, NetworkError, AuthenticationError) as exc:
        log.error("Error fetching open orders: %s", exc)
        print_order_failed(str(exc))
        return 1

    except Exception as exc:  # noqa: BLE001
        log.exception("Unexpected error fetching orders: %s", exc)
        print_order_failed(f"Unexpected error: {exc}")
        return 1


def _handle_balance(_args: argparse.Namespace) -> int:
    """Execute the ``balance`` subcommand."""
    try:
        service = create_order_service()
        balances = service.get_balance()
        print_balance_table(balances)
        return 0

    except (BinanceAPIError, NetworkError, AuthenticationError) as exc:
        log.error("Error fetching balance: %s", exc)
        print_order_failed(str(exc))
        return 1

    except Exception as exc:  # noqa: BLE001
        log.exception("Unexpected error fetching balance: %s", exc)
        print_order_failed(f"Unexpected error: {exc}")
        return 1


def _handle_ping(_args: argparse.Namespace) -> int:
    """Execute the ``ping`` subcommand."""
    from app.client import BinanceFuturesClient
    from app.utils import _BOLD, _GREEN, _RED, _c  # noqa: PLC0415

    try:
        client = BinanceFuturesClient()
        client.ping()
        print(_c("\n  ✅  Binance Futures Testnet is reachable.\n", _GREEN + _BOLD))
        return 0

    except (NetworkError, AuthenticationError) as exc:
        print(_c(f"\n  ❌  Connectivity check failed: {exc}\n", _RED + _BOLD))
        return 1


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

# CLI entry-point

_HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "trade": _handle_trade,
    "cancel": _handle_cancel,
    "orders": _handle_orders,
    "balance": _handle_balance,
    "ping": _handle_ping,
}


def run(argv: list[str] | None = None) -> int:
    """Parse arguments and dispatch to the appropriate command handler.

    Args:
        argv: Argument list (defaults to ``sys.argv[1:]``).

    Returns:
        POSIX exit code (0 = success, non-zero = failure).
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    # Adjust console log level when --verbose is given
    if args.verbose:
        for handler in logging.getLogger().handlers:
            if isinstance(handler, logging.StreamHandler):
                handler.setLevel(logging.DEBUG)
        # Also bump our own logger hierarchy
        logging.getLogger("app").setLevel(logging.DEBUG)

    if not args.no_banner:
        print_banner()

    cmd_handler = _HANDLERS.get(args.command)
    if cmd_handler is None:
        parser.print_help()
        return 1

    return cmd_handler(args)
