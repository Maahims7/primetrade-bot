import pytest
import os
from unittest.mock import patch, MagicMock
from requests.exceptions import ConnectionError

from app.client import BinanceFuturesClient, AuthenticationError, BinanceAPIError, NetworkError

class TestBinanceFuturesClient:
    """Test suite for the BinanceFuturesClient network layer."""

    @patch.dict(os.environ, {"BINANCE_API_SECRET": "secret"}, clear=True)
    def test_init_missing_api_key(self):
        """Test AuthenticationError when BINANCE_API_KEY is missing from env."""
        with pytest.raises(AuthenticationError):
            BinanceFuturesClient()

    @patch.dict(os.environ, {"BINANCE_API_KEY": "key"}, clear=True)
    def test_init_missing_api_secret(self):
        """Test AuthenticationError when BINANCE_API_SECRET is missing from env."""
        with pytest.raises(AuthenticationError):
            BinanceFuturesClient()

    @patch.dict(os.environ, {"BINANCE_API_KEY": "key", "BINANCE_API_SECRET": "secret"}, clear=True)
    def test_sign_adds_timestamp_and_signature(self):
        """Test that _sign() successfully injects a timestamp and HMAC-SHA256 signature."""
        client = BinanceFuturesClient()
        params = {"symbol": "BTCUSDT", "side": "BUY"}
        
        signed_params = client._sign(params)
        
        assert "timestamp" in signed_params
        assert "signature" in signed_params
        assert signed_params["symbol"] == "BTCUSDT"

    @patch.dict(os.environ, {"BINANCE_API_KEY": "key", "BINANCE_API_SECRET": "secret"}, clear=True)
    @patch("app.client.requests.Session.request")
    def test_place_order_post_correct_params(self, mock_request):
        """Test that place_order() correctly POSTs to /fapi/v1/order with the right params."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 12345}
        mock_request.return_value = mock_response

        client = BinanceFuturesClient()
        result = client.place_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.1)

        assert result == {"orderId": 12345}
        mock_request.assert_called_once()
        
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert "/fapi/v1/order" in args[1]
        
        payload = kwargs.get("params") or kwargs.get("data")
        assert payload["symbol"] == "BTCUSDT"
        assert payload["side"] == "BUY"
        assert payload["type"] == "MARKET"
        assert payload["quantity"] == 0.1
        assert "signature" in payload

    @patch.dict(os.environ, {"BINANCE_API_KEY": "key", "BINANCE_API_SECRET": "secret"}, clear=True)
    @patch("app.client.requests.Session.request")
    def test_api_error_on_insufficient_margin(self, mock_request):
        """Test that a 400 response with code -2019 raises a BinanceAPIError."""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": -2019, "msg": "Margin insufficient"}
        mock_request.return_value = mock_response

        client = BinanceFuturesClient()
        
        with pytest.raises(BinanceAPIError) as exc_info:
            client.place_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=1000)
            
        assert "Margin insufficient" in str(exc_info.value)
        assert "-2019" in str(exc_info.value)

    @patch.dict(os.environ, {"BINANCE_API_KEY": "key", "BINANCE_API_SECRET": "secret"}, clear=True)
    @patch("app.client.time.sleep", return_value=None)
    @patch("app.client.requests.Session.request")
    def test_network_error_after_retries(self, mock_request, mock_sleep):
        """Test that a NetworkError is raised after ConnectionError."""
        mock_request.side_effect = ConnectionError("Connection refused")
        
        client = BinanceFuturesClient()
        
        with pytest.raises(NetworkError):
            client.get_account_balance()

    @patch.dict(os.environ, {"BINANCE_API_KEY": "key", "BINANCE_API_SECRET": "secret"}, clear=True)
    @patch("app.client.requests.Session.request")
    def test_cancel_order_sends_delete(self, mock_request):
        """Test that cancel_order() correctly sends a DELETE request."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 98765, "status": "CANCELED"}
        mock_request.return_value = mock_response

        client = BinanceFuturesClient()
        result = client.cancel_order(symbol="BTCUSDT", order_id=98765)

        assert result["status"] == "CANCELED"
        mock_request.assert_called_once()
        
        args, kwargs = mock_request.call_args
        assert args[0] == "DELETE"
        assert "/fapi/v1/order" in args[1]
        
        payload = kwargs.get("params") or kwargs.get("data")
        assert payload["symbol"] == "BTCUSDT"
        assert payload["orderId"] == 98765
