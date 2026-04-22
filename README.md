# 🤖 PrimeTrade Bot

> **Binance Futures Testnet CLI Trading Bot** — Internship Assignment · [primetrade.ai](https://primetrade.ai)

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code Style: PEP8](https://img.shields.io/badge/code%20style-PEP8-orange)](https://pep8.org/)
[![Platform](https://img.shields.io/badge/platform-Binance%20Futures%20Testnet-yellow)](https://testnet.binancefuture.com)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Setup Guide](#-setup-guide)
- [Getting Binance Testnet API Keys](#-getting-binance-testnet-api-keys)
- [CLI Reference](#-cli-reference)
- [Sample Output](#-sample-output)
- [Logging](#-logging)
- [Error Handling](#-error-handling)
- [Project Structure](#-project-structure)
- [Design Decisions](#-design-decisions)
- [Future Improvements](#-future-improvements)
- [Deploying to GitHub](#-deploying-to-github)

---

## 🌐 Overview

**PrimeTrade Bot** is a modular, production-quality Python CLI application that connects to the **Binance Futures Testnet** and simulates cryptocurrency futures trading. Built as part of the PrimeTrade.ai internship assessment, the project demonstrates:

- Clean, maintainable Python architecture following industry best practices
- Professional separation of concerns across CLI, service, client, and validation layers
- Secure credential management with `.env` files
- Robust error handling covering all failure modes (validation, network, API, auth)
- Rich coloured terminal output with structured tabular data
- Rotating file-based logging with timestamps for every operation

> **Note:** This bot targets the **Testnet** only. No real funds are used or required.

---

## ✨ Features

| Feature | Status |
|---|---|
| Place MARKET orders (BUY / SELL) | ✅ |
| Place LIMIT orders (BUY / SELL) | ✅ |
| Cancel open orders by ID | ✅ |
| View all open orders for a symbol | ✅ |
| View futures account balance | ✅ |
| Connectivity ping | ✅ |
| HMAC-SHA256 request signing | ✅ |
| Retry mechanism (3× exponential back-off) | ✅ |
| Rotating file logging (`logs/trading.log`) | ✅ |
| Coloured, boxed CLI output | ✅ |
| Input validation with user-friendly messages | ✅ |
| Secure `.env`-based credential loading | ✅ |
| `--verbose` / debug mode | ✅ |

---

## 🏗 Architecture

```
primetrade_bot/
│
├── main.py                 # Entry-point — delegates to app/cli.py
│
├── app/
│   ├── __init__.py         # Package exports
│   ├── cli.py              # Argument parsing & command dispatch
│   ├── client.py           # Authenticated Binance HTTP client + retry
│   ├── orders.py           # Order service (business logic layer)
│   ├── validators.py       # Pure input validation functions
│   ├── logger.py           # Centralised rotating-file + console logger
│   └── utils.py            # Terminal colours, pretty-print helpers
│
├── logs/
│   ├── .gitkeep
│   └── trading.log         # Auto-created at runtime
│
├── .env.example            # Credential template (safe to commit)
├── .env                    # Your real credentials (git-ignored)
├── .gitignore
├── requirements.txt
└── README.md
```

### Layer Responsibilities

```
┌─────────────────────────────────────────────┐
│                  main.py                    │  Entry-point / exit code
├─────────────────────────────────────────────┤
│                  cli.py                     │  argparse, user I/O, routing
├─────────────────────────────────────────────┤
│                 orders.py                   │  Business logic, validation glue
├──────────────────┬──────────────────────────┤
│   validators.py  │       client.py          │  Input rules │ HTTP + signing
├──────────────────┴──────────────────────────┤
│           utils.py + logger.py              │  Shared helpers (leaf nodes)
└─────────────────────────────────────────────┘
```

Each layer only imports from layers **below** it — no circular dependencies.

---

## 🛠 Prerequisites

- **Python 3.11+** (`python --version`)
- **pip** (bundled with Python)
- A **Binance Futures Testnet** account (free, no real funds needed)
- Internet access to reach `testnet.binancefuture.com`

---

## ⚙ Setup Guide

### 1 — Clone the repository

```bash
git clone https://github.com/<your-username>/primetrade-bot.git
cd primetrade-bot
```

### 2 — Create a virtual environment (recommended)

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows (PowerShell)
venv\Scripts\Activate.ps1
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Configure credentials

```bash
cp .env.example .env
```

Open `.env` in your editor and paste your Binance Testnet API key and secret:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_secret_key_here
```

### 5 — Verify connectivity

```bash
python main.py ping
```

You should see:

```
  ✅  Binance Futures Testnet is reachable.
```

---

## 🔑 Getting Binance Testnet API Keys

1. Open [https://testnet.binancefuture.com](https://testnet.binancefuture.com) in your browser.
2. Click **Log In** → sign in with your **GitHub** account (no real money required).
3. Once logged in, locate the **API Management** section (top-right menu or dashboard).
4. Click **Generate API Key** (or **Create New Key**).
5. **Copy both the API Key and the Secret Key immediately** — the secret is shown only once.
6. Paste both values into your `.env` file as shown in the setup guide above.

> ⚠️ **Testnet keys only work on `testnet.binancefuture.com`** — they will not function on the real Binance exchange.

---

## 📖 CLI Reference

### Global flags

| Flag | Description |
|---|---|
| `--verbose` / `-v` | Print DEBUG-level messages to the console |
| `--no-banner` | Suppress the ASCII art banner |
| `--help` / `-h` | Show help text |

---

### `trade` — Place an order

```bash
python main.py trade \
  --symbol  SYMBOL   \   # e.g. BTCUSDT, ETHUSDT
  --side    SIDE     \   # BUY or SELL
  --type    TYPE     \   # MARKET or LIMIT
  --quantity QTY     \   # e.g. 0.01
  [--price  PRICE]       # Required for LIMIT orders only
```

**Examples:**

```bash
# Market buy 0.01 BTC
python main.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit sell 0.1 ETH at $2 500
python main.py trade --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 2500

# Market sell 5 DOGE
python main.py trade --symbol DOGEUSDT --side SELL --type MARKET --quantity 5
```

---

### `cancel` — Cancel an order

```bash
python main.py cancel --symbol BTCUSDT --order-id 12345678
```

---

### `orders` — List open orders

```bash
# All open orders
python main.py orders

# Open orders for a specific symbol
python main.py orders --symbol ETHUSDT
```

---

### `balance` — Account balance

```bash
python main.py balance
```

---

### `ping` — Connectivity check

```bash
python main.py ping
```

---

## 🖥 Sample Output

### Trade placed (MARKET BUY)

```
 ██████╗ ██████╗ ██╗███╗   ███╗███████╗
██╔══██╗██╔══██╗██║████╗ ████║██╔════╝
██████╔╝██████╔╝██║██╔████╔██║█████╗
██╔═══╝ ██╔══██╗██║██║╚██╔╝██║██╔══╝
██║     ██║  ██║██║██║ ╚═╝ ██║███████╗
╚═╝     ╚═╝  ╚═╝╚═╝╚═╝     ╚═╝╚══════╝
          T R A D E  B O T  v1.0.0
   Binance Futures Testnet  ·  primetrade.ai

┌──────────────────────────────────────────────────────┐
│  📋  ORDER REQUEST SUMMARY                           │
├──────────────────────────────────────────────────────┤
│ Symbol              BTCUSDT                          │
│ Side                BUY                              │
│ Type                MARKET                           │
│ Quantity            0.01                             │
│ Submitted           2024-07-12 09:41:22 UTC          │
└──────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────┐
│  ✅  ORDER PLACED SUCCESSFULLY                       │
├──────────────────────────────────────────────────────┤
│ Order ID            4611685366               │
│ Symbol              BTCUSDT                          │
│ Side                BUY                              │
│ Type                MARKET                           │
│ Status              FILLED                           │
│ Orig Qty            0.01                             │
│ Filled Qty          0.01                             │
│ Avg Price           $57,843.2000                     │
│ Time In Force       GTC                              │
│ Timestamp           2024-07-12 09:41:22 UTC          │
└──────────────────────────────────────────────────────┘
```

### Account balance

```
  💰  ACCOUNT BALANCE  (Futures Testnet)
  ═══════════════════════════════════════════════════════════
  Asset     │  Balance          │  Available        │  Unrealised PnL
  ──────────┼───────────────────┼───────────────────┼────────────────
  USDT      │  9983.47200000    │  9983.47200000    │  +0.0000
  BNB       │  1000.00000000    │  1000.00000000    │  +0.0000
  ═══════════════════════════════════════════════════════════
```

---

## 📝 Logging

Every operation is written to **`logs/trading.log`** with full timestamps and context.

```
2024-07-12 09:41:22 | INFO     | app.orders | place_trade:67 | Trade request — symbol=BTCUSDT side=BUY type=MARKET qty=0.01 price=N/A
2024-07-12 09:41:22 | DEBUG    | app.client | _request:148   | → POST /fapi/v1/order  attempt=1  params={symbol: BTCUSDT, ...}
2024-07-12 09:41:22 | DEBUG    | app.client | _request:157   | ← HTTP 200  endpoint=/fapi/v1/order
2024-07-12 09:41:22 | INFO     | app.orders | place_trade:75 | Order placed successfully — id=4611685366 status=FILLED
```

**Log rotation:**
- Max file size: **5 MB**
- Backup count: **3 files** (`trading.log`, `trading.log.1`, `trading.log.2`, `trading.log.3`)
- Encoding: **UTF-8**

**Log levels:**
| Level | Destination | Content |
|---|---|---|
| `DEBUG` | File only | Full request payloads, response bodies, parameter traces |
| `INFO` | File + console | Operation start/end, order IDs, status |
| `WARNING` | File + console | Retries, ignored parameters, non-fatal issues |
| `ERROR` | File + console | API rejections, auth failures, exceptions |

---

## 🛡 Error Handling

| Error Scenario | User Message |
|---|---|
| Missing `--price` for LIMIT order | `Validation Error: A --price is required for LIMIT orders.` |
| Negative or zero quantity | `Validation Error: Quantity must be greater than 0.` |
| Invalid symbol characters | `Validation Error: Symbol 'BTC/USDT' contains invalid characters.` |
| Invalid side value | `Validation Error: Invalid side 'LONG'. Allowed values: ['BUY', 'SELL'].` |
| Missing API credentials | `Authentication Error: BINANCE_API_KEY is not set.` |
| Binance API rejection | `[HTTP 400] Binance error -2019: Margin is insufficient.` |
| Network timeout (3 retries) | `Network Error: Failed to reach Binance after 3 attempts.` |
| Server error (5xx) | Auto-retried with exponential back-off; failure message if all retries fail |

---

## 🎨 Design Decisions

**Why `requests` instead of `python-binance`?**
Using the raw HTTP client gives full visibility into request construction, signing, and response handling — important for understanding how the Binance API actually works and for a clean, minimal dependency footprint.

**Why `argparse` instead of `typer`?**
`argparse` is a zero-install stdlib module, keeping the dependency list short. It also gives us full control over help text formatting and subparser nesting without the added framework overhead.

**Why a separate `validators.py`?**
Pure validation functions are easy to unit-test in isolation. By raising `ValueError` (not a custom type), the order service and CLI layer each need to catch only one exception type for user-input errors.

**Why `Decimal` for financial values?**
Floating-point arithmetic (`float`) is unsuitable for financial calculations. `Decimal` provides exact base-10 representation — critical for prices and quantities where rounding errors cause incorrect order rejections.

---

## 🚀 Future Improvements

- [ ] **WebSocket price feed** — subscribe to live order book / kline streams for real-time market data
- [ ] **Strategy engine** — pluggable algorithmic strategies (e.g. EMA crossover, RSI-based)
- [ ] **Position management** — track open positions, unrealised PnL, and leverage
- [ ] **Stop-loss / Take-profit** — support `STOP_MARKET` and `TAKE_PROFIT_MARKET` order types
- [ ] **Database persistence** — store trade history in SQLite / PostgreSQL via SQLAlchemy
- [ ] **Async I/O** — rewrite the client with `httpx` + `asyncio` for concurrent multi-symbol trading
- [ ] **Paper trading mode** — simulate trades locally without hitting any API
- [ ] **Web dashboard** — FastAPI + React frontend displaying live P&L, trade history, and charts
- [ ] **Telegram / Slack alerts** — push notifications for fills, rejections, and balance thresholds
- [ ] **Unit + integration tests** — `pytest` suite with `responses` library for HTTP mocking
- [ ] **Docker image** — containerise for one-command deployment (`docker run primetrade-bot trade ...`)
- [ ] **CI/CD pipeline** — GitHub Actions workflow for linting, testing, and Docker build on push

---

## 🐙 Deploying to GitHub

```bash
# 1. Initialise Git (skip if already done)
git init
git branch -M main

# 2. Stage all files (the .gitignore will protect .env automatically)
git add .

# 3. Commit
git commit -m "feat: initial PrimeTrade Bot implementation"

# 4. Create a new repo on GitHub, then push
git remote add origin https://github.com/<your-username>/primetrade-bot.git
git push -u origin main
```

> ✅ Double-check that `.env` is listed in `.gitignore` **before** your first push.
> Run `git status` and confirm `.env` does **not** appear in the staged files.

---

## 📄 License

This project is released under the [MIT License](LICENSE).

---

<div align="center">

Built with ❤️ for the **PrimeTrade.ai** internship programme.

</div>
