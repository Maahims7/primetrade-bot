import pytest
from unittest.mock import MagicMock

from app.orders import OrderService
from app.client import BinanceAPIError

class TestOrderService:
    """Test suite for the OrderService business logic layer."""

    def test_place_trade_market_buy(self, order_service, mock_client):
        """Test MARKET BUY places an order without a price or timeInForce."""
        mock_client.place_order.return_value = {"orderId": 1, "status": "NEW"}
        
        result = order_service.place_trade(
            symbol="btcusdt",
            side="buy",
            order_type="market",
            quantity=0.01,
            price=None
        )
        
        assert result["orderId"] == 1
        mock_client.place_order.assert_called_once_with(
            symbol="BTCUSDT",
            side="BUY",
            type="MARKET",
            quantity="0.01"
        )

    def test_place_trade_limit_sell(self, order_service, mock_client):
        """Test LIMIT SELL payload includes price and timeInForce='GTC'."""
        mock_client.place_order.return_value = {"orderId": 2, "status": "NEW"}
        
        result = order_service.place_trade(
            symbol="ethusdt",
            side="sell",
            order_type="limit",
            quantity=0.5,
            price=2500
        )
        
        assert result["orderId"] == 2
        mock_client.place_order.assert_called_once_with(
            symbol="ETHUSDT",
            side="SELL",
            type="LIMIT",
            quantity="0.5",
            price="2500",
            timeInForce="GTC"
        )

    def test_place_trade_limit_no_price(self, order_service, mock_client):
        """Test LIMIT order with no price raises ValueError and does NOT call client."""
        with pytest.raises(ValueError):
            order_service.place_trade(
                symbol="ethusdt",
                side="sell",
                order_type="limit",
                quantity=0.5,
                price=None
            )
            
        mock_client.place_order.assert_not_called()

    def test_place_trade_propagates_api_error(self, order_service, mock_client):
        """Test place_trade propagates BinanceAPIError from client unchanged."""
        mock_client.place_order.side_effect = BinanceAPIError("Margin insufficient", status_code=400)
        
        with pytest.raises(BinanceAPIError):
            order_service.place_trade(
                symbol="btcusdt",
                side="buy",
                order_type="market",
                quantity=100
            )
            
        mock_client.place_order.assert_called_once_with(
            symbol="BTCUSDT",
            side="BUY",
            type="MARKET",
            quantity="100"
        )

    def test_cancel_order(self, order_service, mock_client):
        """Test cancel_order correctly calls the client."""
        mock_client.cancel_order.return_value = {"orderId": 123, "status": "CANCELED"}
        
        result = order_service.cancel_order("btcusdt", 123)
        
        assert result["status"] == "CANCELED"
        mock_client.cancel_order.assert_called_once_with("BTCUSDT", 123)

    def test_get_open_orders(self, order_service, mock_client):
        """Test get_open_orders correctly calls the client."""
        mock_client.get_open_orders.return_value = [{"orderId": 1}]
        
        result = order_service.get_open_orders("btcusdt")
        
        assert len(result) == 1
        mock_client.get_open_orders.assert_called_once_with("BTCUSDT")

    def test_get_balance(self, order_service, mock_client):
        """Test get_balance correctly calls the client."""
        mock_client.get_account_balance.return_value = [{"asset": "USDT", "balance": "100"}]
        
        result = order_service.get_balance()
        
        assert len(result) == 1
        mock_client.get_account_balance.assert_called_once_with()
