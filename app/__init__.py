"""
app
---
PrimeTrade Bot — application package.

Exposes the public surface of the library so importers can write::

    from app import OrderService, BinanceFuturesClient

without knowing the exact internal module layout.
"""

from app.client import AuthenticationError, BinanceAPIError, BinanceFuturesClient, NetworkError
from app.orders import OrderService, create_order_service
from app.validators import validate_trade_inputs

__all__ = [
    "BinanceFuturesClient",
    "BinanceAPIError",
    "AuthenticationError",
    "NetworkError",
    "OrderService",
    "create_order_service",
    "validate_trade_inputs",
]
