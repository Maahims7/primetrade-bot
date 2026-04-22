import pytest
from unittest.mock import patch, MagicMock
from app.cli import run

class TestCLI:
    """Test suite for the CLI argument parsing and routing."""

    @patch("app.cli.create_order_service")
    def test_trade_market_buy_success(self, mock_create_os, capsys):
        """Test a valid market buy command executes successfully."""
        mock_service = MagicMock()
        mock_service.place_trade.return_value = {"orderId": 999, "status": "NEW"}
        mock_create_os.return_value = mock_service

        args = ["--no-banner", "trade", "--symbol", "BTCUSDT", "--side", "BUY", "--type", "MARKET", "--quantity", "0.01"]
        exit_code = run(args)

        assert exit_code == 0
        mock_service.place_trade.assert_called_once()
        
        # Safely extract kwargs to avoid type mismatches (Decimal vs float vs str)
        call_kwargs = mock_service.place_trade.call_args.kwargs
        assert call_kwargs["symbol"] == "BTCUSDT"
        assert call_kwargs["side"] == "BUY"
        assert call_kwargs["order_type"] == "MARKET"
        assert str(call_kwargs["quantity"]) == "0.01"
        
        captured = capsys.readouterr()
        assert "ORDER" in captured.out.upper() or "SUCCESS" in captured.out.upper()

    @patch("app.cli.create_order_service")
    def test_trade_limit_no_price(self, mock_create_os, capsys):
        """Test that a LIMIT order missing a price returns an error code."""
        mock_service = MagicMock()
        mock_service.place_trade.side_effect = ValueError("LIMIT orders require a price")
        mock_create_os.return_value = mock_service

        args = ["--no-banner", "trade", "--symbol", "BTCUSDT", "--side", "BUY", "--type", "LIMIT", "--quantity", "0.01"]
        exit_code = run(args)

        assert exit_code == 1
        
        captured = capsys.readouterr()
        assert "FAILED" in captured.out.upper() or "FAILED" in captured.err.upper()

    def test_trade_invalid_side(self, capsys):
        """Test that argparse rejects invalid choices and raises SystemExit."""
        args = ["--no-banner", "trade", "--symbol", "BTCUSDT", "--side", "INVALID", "--type", "MARKET", "--quantity", "0.01"]
        
        with pytest.raises(SystemExit):
            run(args)
            
        captured = capsys.readouterr()
        assert "error" in captured.err.lower() or "error" in captured.out.lower()

    @patch("app.cli.create_order_service")
    def test_cancel_order_success(self, mock_create_os, capsys):
        """Test that the cancel command routes correctly and returns 0."""
        mock_service = MagicMock()
        mock_service.cancel_order.return_value = {"orderId": 12345, "status": "CANCELED"}
        mock_create_os.return_value = mock_service

        args = ["--no-banner", "cancel", "--symbol", "BTCUSDT", "--order-id", "12345"]
        exit_code = run(args)

        assert exit_code == 0
        mock_service.cancel_order.assert_called_once()
        
        call_kwargs = mock_service.cancel_order.call_args.kwargs
        assert call_kwargs["symbol"] == "BTCUSDT"
        assert str(call_kwargs["order_id"]) == "12345"

    @patch("app.cli.create_order_service")
    def test_orders_list_success(self, mock_create_os, capsys):
        """Test that the orders command handles empty lists successfully."""
        mock_service = MagicMock()
        mock_service.get_open_orders.return_value = []
        mock_create_os.return_value = mock_service

        args = ["--no-banner", "orders", "--symbol", "ETHUSDT"]
        exit_code = run(args)

        assert exit_code == 0
        mock_service.get_open_orders.assert_called_once()
        assert mock_service.get_open_orders.call_args.kwargs["symbol"] == "ETHUSDT"

    @patch("app.cli.create_order_service")
    def test_balance_success(self, mock_create_os, capsys):
        """Test that the balance command executes correctly."""
        mock_service = MagicMock()
        mock_service.get_balance.return_value = [{"asset": "USDT", "balance": "1000.00"}]
        mock_create_os.return_value = mock_service

        args = ["--no-banner", "balance"]
        exit_code = run(args)

        assert exit_code == 0
        mock_service.get_balance.assert_called_once()

    @patch("app.client.BinanceFuturesClient")
    def test_ping_success(self, mock_client_class, capsys):
        """Test that the ping command executes successfully via the client."""
        mock_client_instance = MagicMock()
        mock_client_instance.ping.return_value = {"msg": "pong"}
        mock_client_class.return_value = mock_client_instance

        args = ["--no-banner", "ping"]
        exit_code = run(args)

        assert exit_code == 0
        mock_client_instance.ping.assert_called_once()
