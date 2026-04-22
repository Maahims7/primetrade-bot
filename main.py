#!/usr/bin/env python3
"""
main.py
-------
Entry-point for the PrimeTrade Bot CLI.

All logic lives in app/cli.py; this file simply delegates and
propagates the POSIX exit code so the shell receives the right value.

Usage
-----
  python main.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  python main.py trade --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 2500
  python main.py cancel --symbol BTCUSDT --order-id 12345
  python main.py orders --symbol BTCUSDT
  python main.py balance
  python main.py ping
  python main.py --help
"""

import sys

from app.cli import run

if __name__ == "__main__":
    sys.exit(run())
