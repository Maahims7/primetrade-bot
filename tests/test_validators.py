import pytest
from decimal import Decimal
from app.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_order_id,
    validate_trade_inputs
)

class TestValidators:
    """Test suite for the validators module."""

    @pytest.mark.parametrize("symbol, expected", [
        ("btcusdt", "BTCUSDT"),
        (" ethusdt ", "ETHUSDT"),  # Testing strip as well
    ])
    def test_validate_symbol_valid(self, symbol, expected):
        """Test that valid symbols are correctly uppercased and returned."""
        assert validate_symbol(symbol) == expected

    @pytest.mark.parametrize("symbol", [
        "",          # Empty string
        "BTC/USDT",  # Contains special character
        "X",         # Too short
    ])
    def test_validate_symbol_invalid(self, symbol):
        """Test that invalid symbols raise a ValueError."""
        with pytest.raises(ValueError):
            validate_symbol(symbol)


    @pytest.mark.parametrize("side, expected", [
        ("buy", "BUY"),
        ("SELL", "SELL"),
    ])
    def test_validate_side_valid(self, side, expected):
        """Test that valid order sides ('buy' or 'sell') are accepted and uppercased."""
        assert validate_side(side) == expected

    @pytest.mark.parametrize("side", [
        "LONG",
        "SHORT",
        "",
    ])
    def test_validate_side_invalid(self, side):
        """Test that invalid sides like 'LONG' or empty strings raise a ValueError."""
        with pytest.raises(ValueError):
            validate_side(side)


    @pytest.mark.parametrize("order_type, expected", [
        ("market", "MARKET"),
        ("LIMIT", "LIMIT"),
    ])
    def test_validate_order_type_valid(self, order_type, expected):
        """Test that valid order types are accepted and uppercased."""
        assert validate_order_type(order_type) == expected


    @pytest.mark.parametrize("quantity, expected", [
        (0.01, Decimal("0.01")),
        ("0.5", Decimal("0.5")),
        (10, Decimal("10")),
    ])
    def test_validate_quantity_valid(self, quantity, expected):
        """Test that valid quantities are successfully parsed into Decimals."""
        assert validate_quantity(quantity) == expected

    @pytest.mark.parametrize("quantity", [
        0,       # Zero is invalid for trades
        -1,      # Negative is invalid
        "abc",   # Non-numeric string
        "",      # Empty string
    ])
    def test_validate_quantity_invalid(self, quantity):
        """Test that zero, negative, or non-numeric quantities raise a ValueError."""
        with pytest.raises(ValueError):
            validate_quantity(quantity)


    @pytest.mark.parametrize("price, order_type, expected", [
        (65000, "LIMIT", Decimal("65000")),
        ("2500.50", "LIMIT", Decimal("2500.50")),
        (None, "MARKET", None),
    ])
    def test_validate_price_valid(self, price, order_type, expected):
        """Test that limit prices are parsed to Decimals, and market prices safely return None."""
        assert validate_price(price, order_type) == expected

    @pytest.mark.parametrize("price, order_type", [
        (None, "LIMIT"),   # Limit orders MUST have a price
        (-100, "LIMIT"),   # Negative price is invalid
        (0, "LIMIT"),      # Zero price is invalid
        ("abc", "LIMIT"),  # Non-numeric price
    ])
    def test_validate_price_invalid(self, price, order_type):
        """Test that invalid prices, or missing prices on LIMIT orders, raise a ValueError."""
        with pytest.raises(ValueError):
            validate_price(price, order_type)


    @pytest.mark.parametrize("order_id, expected", [
        (12345, 12345),
        ("98765", 98765),
    ])
    def test_validate_order_id_valid(self, order_id, expected):
        """Test that valid order IDs are parsed as integers."""
        assert validate_order_id(order_id) == expected


    def test_validate_trade_inputs_market_success(self):
        """Test that a full MARKET order returns a cleaned dict without requiring a price."""
        result = validate_trade_inputs(
            symbol="btcusdt",
            side="buy",
            order_type="market",
            quantity=0.01,
            price=None
        )
        
        assert result["symbol"] == "BTCUSDT"
        assert result["side"] == "BUY"
        assert result["type"] == "MARKET"
        assert result["quantity"] == Decimal("0.01")
        # Ensure price is either None or not included, depending on your exact implementation
        assert result.get("price") is None

    def test_validate_trade_inputs_limit_success(self):
        """Test that a full LIMIT order returns a cleaned dict including a Decimal price."""
        result = validate_trade_inputs(
            symbol="ethusdt",
            side="sell",
            order_type="limit",
            quantity="0.1",
            price=2500
        )
        
        assert result["symbol"] == "ETHUSDT"
        assert result["side"] == "SELL"
        assert result["type"] == "LIMIT"
        assert result["quantity"] == Decimal("0.1")
        assert result["price"] == Decimal("2500")

    def test_validate_trade_inputs_limit_no_price(self):
        """Test that a full LIMIT order with a missing price correctly raises a ValueError."""
        with pytest.raises(ValueError):
            validate_trade_inputs(
                symbol="ethusdt",
                side="sell",
                order_type="limit",
                quantity=0.1,
                price=None
            )
