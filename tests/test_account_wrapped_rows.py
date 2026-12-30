"""
Tests of the operation descriptions that Degiro wraps onto a second
row of the account statement.

Attributes:
    WRAPPED_QUANTITY: Units of the sale whose description is wrapped.
    WRAPPED_AMOUNT: EUR amount of the sale whose description is
        wrapped.
    WRAPPED_THOUSANDS_QUANTITY: Units of the wrapped sale whose
        quantity carries a thousands separator.
    WRAPPED_THOUSANDS_AMOUNT: EUR amount of the wrapped sale whose
        quantity carries a thousands separator.
"""

# Standard libraries
import logging
from decimal import Decimal
from pathlib import Path
from typing import Final

# 3pps
import pytest

# Own modules
from degiro_renta import parse_account_xlsx
from tests.conftest import account_row, connectivity_total, write_account_xlsx

WRAPPED_QUANTITY: Final[int] = 120
WRAPPED_AMOUNT: Final[Decimal] = Decimal(value="1828.32")
WRAPPED_THOUSANDS_QUANTITY: Final[int] = 3000
WRAPPED_THOUSANDS_AMOUNT: Final[Decimal] = Decimal(value="45708.0")


class TestAccountWrappedRows:
    """
    Tests of the operation descriptions that Degiro wraps onto a
    second row, and of the operation rows that cannot be parsed.
    """

    def test_wrapped_description_is_parsed_as_an_operation(
        self, tmp_path: Path
    ) -> None:
        """
        A description wrapped onto a second row still yields an
        operation.

        The tail row carries the ``@price`` fragment the operation regex
        needs. Without folding it back the sale used to be dropped
        without trace, understating the reported capital gain.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        path = write_account_xlsx(
            path=tmp_path / "wrapped.xlsx", rows=wrapped_description_rows()
        )

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1

        operation = ops[0]

        assert operation.isin == "IE0000000011"
        assert operation.quantity == WRAPPED_QUANTITY
        assert operation.amount_eur == WRAPPED_AMOUNT
        assert operation.fee_eur == Decimal(value=-1)
        assert operation.product == "Qux Global Sector UCITS ETF USD A"

    def test_unparseable_operation_row_is_reported(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        An operation row the regex cannot parse is logged as an error.

        Silently dropping such a row removes a real trade from the
        fiscal report, so the discrepancy must be visible to the user.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Venta 120 Something With No Price Marker",
                currency="EUR",
                amount=1828.32,
                isin="IE0000000011",
                order_id="ORDER1",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "broken.xlsx", rows=rows)

        with caplog.at_level(level=logging.ERROR):
            statement = parse_account_xlsx(path=path)
            ops = statement.operations

        assert ops == ()
        assert "ilegible" in caplog.text
        assert "NO se" in caplog.text
        assert "IE0000000011" in caplog.text
        assert any(r.levelname == "ERROR" for r in caplog.records)

    def test_continuation_row_does_not_start_a_new_group(self, tmp_path: Path) -> None:
        """
        A continuation row never becomes an operation of its own.

        It carries no date, ISIN nor amount, so it must be folded into
        the preceding row instead of being grouped and parsed
        separately.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        path = write_account_xlsx(
            path=tmp_path / "wrapped.xlsx", rows=wrapped_description_rows()
        )

        statement = parse_account_xlsx(path=path)
        ops, fees = statement.operations, connectivity_total(statement=statement)

        assert len(ops) == 1
        assert fees == Decimal(value=0)

    def test_wrapped_description_with_thousands_quantity(self, tmp_path: Path) -> None:
        """
        A wrapped row whose quantity carries a thousands separator
        parses.

        Both defects hit the same description. The tail row supplies the
        ``@price`` fragment and the head row the Spanish-notation
        quantity, so a 3000-unit trade needs the two fixes at once
        to reach the fiscal report.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        continuation: list[object] = [None] * 12
        continuation[5] = "USD A@15,236 EUR (IE0000000011)"

        rows = [
            account_row(
                description="Venta 3.000 Qux Global Sector UCITS ETF ",
                currency="EUR",
                amount=float(WRAPPED_THOUSANDS_AMOUNT),
                isin="IE0000000011",
                order_id="ORDER-K",
            ),
            continuation,
        ]
        path = write_account_xlsx(path=tmp_path / "wrapped_k.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1
        assert ops[0].quantity == WRAPPED_THOUSANDS_QUANTITY
        assert ops[0].amount_eur == WRAPPED_THOUSANDS_AMOUNT
        assert ops[0].product == "Qux Global Sector UCITS ETF USD A"


def wrapped_description_rows() -> list[list[object]]:
    """
    Build a sale whose description Degiro wrapped onto a second row.

    The first row keeps the leading text and the amount; the tail with
    the ``@price`` fragment lands on a row with every other column
    empty, exactly as the real export does for long product names.

    Returns:
        Account-statement rows: the fee, the truncated sale row and its
        continuation row.
    """

    continuation: list[object] = [None] * 12
    continuation[5] = "USD A@15,236 EUR (IE0000000011)"

    return [
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-1,
            isin="IE0000000011",
            order_id="ORDER1",
        ),
        account_row(
            description="Venta 120 Qux Global Sector UCITS ETF ",
            currency="EUR",
            amount=float(WRAPPED_AMOUNT),
            isin="IE0000000011",
            order_id="ORDER1",
        ),
        continuation,
    ]
