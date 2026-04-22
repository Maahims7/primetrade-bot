import pytest
from unittest.mock import MagicMock
from app.client import BinanceFuturesClient
from app.orders import OrderService

@pytest.fixture
def mock_client():
    """Returns a MagicMock of the BinanceFuturesClient."""
    return MagicMock(spec=BinanceFuturesClient)

@pytest.fixture
def order_service(mock_client):
    """Returns an OrderService instance injected with the mock client."""
    return OrderService(client=mock_client)

@pytest.fixture
def sample_order_response():
    """Returns a valid fake Binance order response dictionary."""
    return {
        "orderId": 123456789,
        "symbol": "BTCUSDT",
        "status": "NEW",
        "clientOrderId": "test_order_1",
        "price": "0",
        "origQty": "0.01",
        "executedQty": "0",
        "cumQuote": "0",
        "timeInForce": "GTC",
        "type": "MARKET",
        "reduceOnly": False,
        "closePosition": False,
        "side": "BUY",
        "positionSide": "BOTH",
        "stopPrice": "0",
        "workingType": "CONTRACT_PRICE",
        "priceProtect": False,
        "origType": "MARKET",
        "updateTime": 1680000000000
    }
