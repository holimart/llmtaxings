"""ČNB (Czech National Bank) exchange rate API client."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from functools import lru_cache
import requests
from lxml import etree


CNB_DAILY_XML = "https://www.cnb.cz/cs/financni_trhy/devizovy_trh/kurzy_devizoveho_trhu/denni_kurz.xml"
CNB_YEAR_XML = "https://www.cnb.cz/cs/financni_trhy/devizovy_trh/kurzy_devizoveho_trhu/rok.xml"


@dataclass
class ExchangeRate:
    """Exchange rate from ČNB."""

    currency: str  # ISO code (EUR, USD, etc.)
    amount: int  # Amount of units (usually 1, but can be 100 for JPY, etc.)
    rate: Decimal  # Rate in CZK
    country: str
    date: date

    @property
    def rate_per_unit(self) -> Decimal:
        """Get the rate per single unit of currency."""
        return self.rate / self.amount

    def convert_to_czk(self, foreign_amount: Decimal | float) -> Decimal:
        """Convert foreign currency amount to CZK."""
        return Decimal(str(foreign_amount)) * self.rate_per_unit

    def convert_from_czk(self, czk_amount: Decimal | float) -> Decimal:
        """Convert CZK amount to foreign currency."""
        return Decimal(str(czk_amount)) / self.rate_per_unit


class CnbRates:
    """Client for Czech National Bank exchange rates."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "czech-tax-tools/0.1.0",
        })

    def _parse_daily_xml(self, xml_content: bytes, for_date: date) -> dict[str, ExchangeRate]:
        """Parse daily exchange rate XML from ČNB."""
        rates = {}
        root = etree.fromstring(xml_content)

        for row in root.iter("radek"):
            currency = row.get("kod")
            if currency:
                rates[currency] = ExchangeRate(
                    currency=currency,
                    amount=int(row.get("mnozstvi", "1")),
                    rate=Decimal(row.get("kurz", "0").replace(",", ".")),
                    country=row.get("zeme", ""),
                    date=for_date,
                )

        return rates

    @lru_cache(maxsize=365)
    def get_daily_rates(self, for_date: date | None = None) -> dict[str, ExchangeRate]:
        """Get exchange rates for a specific date.

        Args:
            for_date: Date to get rates for. Defaults to today.
                     If the date is a weekend/holiday, returns nearest valid date.

        Returns:
            Dictionary mapping currency codes to ExchangeRate objects.
        """
        if for_date is None:
            for_date = date.today()

        params = {"date": for_date.strftime("%d.%m.%Y")}
        response = self.session.get(CNB_DAILY_XML, params=params)
        response.raise_for_status()

        return self._parse_daily_xml(response.content, for_date)

    def get_rate(
        self, currency: str, for_date: date | None = None
    ) -> ExchangeRate | None:
        """Get exchange rate for a specific currency and date.

        Args:
            currency: ISO currency code (EUR, USD, etc.)
            for_date: Date to get rate for. Defaults to today.

        Returns:
            ExchangeRate or None if currency not found.
        """
        rates = self.get_daily_rates(for_date)
        return rates.get(currency.upper())

    def convert_to_czk(
        self,
        amount: Decimal | float,
        currency: str,
        for_date: date | None = None,
    ) -> Decimal | None:
        """Convert foreign currency to CZK.

        Args:
            amount: Amount in foreign currency
            currency: ISO currency code
            for_date: Date for exchange rate

        Returns:
            Amount in CZK, or None if currency not found.
        """
        rate = self.get_rate(currency, for_date)
        if rate:
            return rate.convert_to_czk(amount)
        return None

    def get_annual_average_rate(self, currency: str, year: int) -> Decimal | None:
        """Get annual average exchange rate for tax purposes.

        For tax calculations, Czech law often requires using the
        annual average rate published by ČNB.

        Args:
            currency: ISO currency code
            year: Year to get average for

        Returns:
            Annual average rate per unit, or None if not found.
        """
        # ČNB provides annual averages - fetch year XML
        params = {"rok": str(year)}
        response = self.session.get(CNB_YEAR_XML, params=params)

        if response.status_code != 200:
            return None

        try:
            root = etree.fromstring(response.content)

            for row in root.iter("radek"):
                if row.get("kod") == currency.upper():
                    rate_str = row.get("kurz", "0").replace(",", ".")
                    amount = int(row.get("mnozstvi", "1"))
                    return Decimal(rate_str) / amount
        except etree.XMLSyntaxError:
            pass

        return None


# Convenience functions
_default_client: CnbRates | None = None


def get_client() -> CnbRates:
    """Get or create default CnbRates client."""
    global _default_client
    if _default_client is None:
        _default_client = CnbRates()
    return _default_client


def get_rate(currency: str, for_date: date | str | None = None) -> ExchangeRate | None:
    """Get exchange rate for a currency.

    Args:
        currency: ISO currency code (EUR, USD, etc.)
        for_date: Date string (DD.MM.YYYY or YYYY-MM-DD) or date object

    Returns:
        ExchangeRate or None if not found.
    """
    if isinstance(for_date, str):
        # Try common date formats
        for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                for_date = datetime.strptime(for_date, fmt).date()
                break
            except ValueError:
                continue
        else:
            for_date = None

    return get_client().get_rate(currency, for_date)


def convert_to_czk(
    amount: Decimal | float, currency: str, for_date: date | str | None = None
) -> Decimal | None:
    """Convert foreign currency to CZK."""
    if isinstance(for_date, str):
        for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                for_date = datetime.strptime(for_date, fmt).date()
                break
            except ValueError:
                continue
        else:
            for_date = None

    return get_client().convert_to_czk(amount, currency, for_date)
