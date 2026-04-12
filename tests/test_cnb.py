"""Tests for CNB exchange rate client."""

import pytest
from datetime import date
from decimal import Decimal
from czech_tax.cnb import CnbRates, ExchangeRate


class TestCnbRates:
    """Test cases for CNB exchange rate client."""

    def test_exchange_rate_dataclass(self):
        """Test ExchangeRate structure."""
        rate = ExchangeRate(
            currency="EUR",
            amount=1,
            rate=Decimal("25.50"),
            country="EMU",
            date=date(2024, 1, 15),
        )

        assert rate.currency == "EUR"
        assert rate.rate_per_unit == Decimal("25.50")

    def test_exchange_rate_conversion(self):
        """Test currency conversion."""
        rate = ExchangeRate(
            currency="EUR",
            amount=1,
            rate=Decimal("25.00"),
            country="EMU",
            date=date(2024, 1, 15),
        )

        czk = rate.convert_to_czk(100)
        assert czk == Decimal("2500.00")

        eur = rate.convert_from_czk(2500)
        assert eur == Decimal("100.00")

    def test_exchange_rate_with_amount(self):
        """Test rate with amount > 1 (like JPY)."""
        rate = ExchangeRate(
            currency="JPY",
            amount=100,
            rate=Decimal("16.50"),
            country="Japonsko",
            date=date(2024, 1, 15),
        )

        # Rate is for 100 JPY
        assert rate.rate_per_unit == Decimal("0.165")

        # 1000 JPY = 165 CZK
        czk = rate.convert_to_czk(1000)
        assert czk == Decimal("165.0")


class TestCnbRatesIntegration:
    """Integration tests for CNB API (requires network)."""

    @pytest.mark.skip(reason="Requires network access")
    def test_get_daily_rates(self):
        """Test fetching daily rates."""
        client = CnbRates()
        rates = client.get_daily_rates()

        assert "EUR" in rates
        assert "USD" in rates
        assert rates["EUR"].currency == "EUR"

    @pytest.mark.skip(reason="Requires network access")
    def test_get_rate_for_date(self):
        """Test fetching rate for specific date."""
        client = CnbRates()
        rate = client.get_rate("EUR", date(2024, 1, 15))

        assert rate is not None
        assert rate.currency == "EUR"
        assert rate.date == date(2024, 1, 15)
