"""
Tests of the warnings the parser raises for dividend withholdings and
for operations with no order number.

Attributes:
    ISIN: ISIN of the dividend and trade rows of the tests.
"""

# Standard libraries
import logging
from decimal import Decimal
from pathlib import Path
from typing import Final

# 3pps
import pytest

# Own modules
from tests.conftest import account_row, parse_rows

ISIN: Final[str] = "ES0000000001"


class TestParserWarnings:
    """
    Tests of the warnings the parser raises for withholdings with no
    matching dividend and for operations with no order number.
    """

    def test_a_refund_in_the_same_payment_reduces_the_withholding(
        self,
        tmp_path: Path,
    ) -> None:
        """
        A positive withholding row gives back part of what was withheld.

        Adding it by absolute value would withhold 24 where 14 was kept.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        statement = parse_rows(
            tmp_path=tmp_path,
            rows=[
                dividend_row(amount="100"),
                withholding_row(amount="-19"),
                withholding_row(amount="5"),
            ],
        )

        assert statement.dividends[0].gross_eur == Decimal(value="100")
        assert statement.dividends[0].withholding_eur == Decimal(value="14")

    def test_a_refund_on_another_day_is_warned_about(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A refund posted apart from its dividend is named, not dropped.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            dividend_row(amount="100"),
            withholding_row(amount="-19"),
            withholding_row(amount="5", day="20-06-2026"),
        ]

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert statement.dividends[0].withholding_eur == Decimal(value="19")
        assert "sin dividendo que la acompañe" in caplog.text
        assert "20-06-2026" in caplog.text

    def test_a_withholding_with_no_dividend_is_warned_about(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A withholding that no payment takes in is never silently lost.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(
                tmp_path=tmp_path, rows=[withholding_row(amount="-19")]
            )

        assert statement.dividends == ()
        assert "sin dividendo que la acompañe" in caplog.text

    def test_a_withholding_in_another_currency_is_warned_about(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A withholding in a currency other than the dividend's is not
        used.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            dividend_row(amount="100"),
            account_row(
                description="Retención del dividendo",
                currency="USD",
                amount="-19",
                isin=ISIN,
                date_str="10-06-2026",
                time="08:00",
            ),
        ]

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert statement.dividends[0].withholding_eur == Decimal(value="0")
        assert "sin dividendo que la acompañe" in caplog.text

    def test_a_dividend_with_its_withholding_raises_no_warning(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        The usual payment, withholding included, is not noise.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        with caplog.at_level(level=logging.WARNING):
            parse_rows(
                tmp_path=tmp_path,
                rows=[dividend_row(amount="100"), withholding_row(amount="-19")],
            )

        assert "sin dividendo que la acompañe" not in caplog.text

    def test_operations_with_no_order_number_are_warned_about(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        An ISIN change booked as a sale and a purchase is flagged.

        Degiro gives those rows no order number and they are usually not
        a transmission, so taking them for one must not go unnoticed.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Old Co@10 EUR (IE0000000001)",
                currency="EUR",
                amount="-100",
                isin="IE0000000001",
                order_id="ORD-1",
                date_str="05-01-2026",
            ),
            account_row(
                description="Venta 10 Old Co@12 EUR (IE0000000001)",
                currency="EUR",
                amount="120",
                isin="IE0000000001",
                date_str="01-03-2026",
            ),
            account_row(
                description="Compra 10 New Co@12 EUR (IE0000000002)",
                currency="EUR",
                amount="-120",
                isin="IE0000000002",
                date_str="01-03-2026",
            ),
        ]

        with caplog.at_level(level=logging.WARNING):
            parse_rows(tmp_path=tmp_path, rows=rows)

        assert "2 operación(es) sin número de orden" in caplog.text
        assert "IE0000000001" in caplog.text
        assert "IE0000000002" in caplog.text
        assert "01-03-2026" in caplog.text

    def test_operations_with_an_order_number_raise_no_warning(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A normal trade carries its order number and is left alone.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Foo@10 EUR (ES0000000001)",
                currency="EUR",
                amount="-100",
                isin=ISIN,
                order_id="ORD-1",
            )
        ]

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert len(statement.operations) == 1
        assert "sin número de orden" not in caplog.text


def dividend_row(amount: str, *, day: str = "10-06-2026") -> list[object]:
    """
    Build the gross dividend row of a payment.

    Args:
        amount: Variation amount (column 8), written to the cell
            unchanged.
        day: Date of the row in ``dd-mm-yyyy`` format.

    Returns:
        Twelve cell values ready to append to a worksheet.
    """

    return account_row(
        description="Dividendo",
        currency="EUR",
        amount=amount,
        isin=ISIN,
        date_str=day,
        time="08:00",
    )


def withholding_row(amount: str, *, day: str = "10-06-2026") -> list[object]:
    """
    Build a withholding row, or the refund of one when positive.

    Args:
        amount: Variation amount (column 8), written to the cell
            unchanged.
        day: Date of the row in ``dd-mm-yyyy`` format.

    Returns:
        Twelve cell values ready to append to a worksheet.
    """

    return account_row(
        description="Retención del dividendo",
        currency="EUR",
        amount=amount,
        isin=ISIN,
        date_str=day,
        time="08:00",
    )
