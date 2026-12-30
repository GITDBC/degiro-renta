"""
Tests of the refunds of costs: the Degiro fee refund promotion, which
repays the transaction costs charged before it, and the refund of a
tax of an instrument, such as the Spanish Transaction Tax that Degiro
pays back the day after a purchase sold the same day.

Attributes:
    ISIN: ISIN of the instrument every purchase of the tests buys.
    REFUND: Description of the refund row in the account statement.
    TAX: Description of the Spanish Transaction Tax rows.
"""

# Standard libraries
import logging
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Final

# 3pps
import pytest

# Own modules
from degiro_renta import calculate_fifo
from degiro_renta.domain.operations import Operation
from tests.conftest import account_row, parse_rows

ISIN: Final[str] = "ES0000000001"
REFUND: Final[str] = "Promoción DEGIRO reembolso"
TAX: Final[str] = "Spanish Transaction Tax"


class TestFeeRefund:
    """
    Tests of the order in which a refund repays the costs, of the costs
    it leaves aside, of the income reported for what it cannot absorb,
    of its warnings, and of the refunds of a tax of an instrument.
    """

    def test_the_refund_repays_the_oldest_costs_first(self, tmp_path: Path) -> None:
        """
        The refund repays the oldest costs first, up to the order that
        exhausts it.

        The costs are 2, 2 and 2. The refund of 3 repays the first and
        half of the second, and the third is charged in full.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            *trade(order="A", day="10-01-2026", cost=2),
            *trade(order="B", day="11-01-2026", cost=2),
            *trade(order="C", day="12-01-2026", cost=2),
            refund(amount=3),
        ]

        fees, other = parse(tmp_path=tmp_path, rows=rows)

        assert fees == [Decimal(value=0), Decimal(value=1), Decimal(value=2)]
        assert other == 0

    def test_a_tax_charged_beside_the_cost_is_not_repaid(self, tmp_path: Path) -> None:
        """
        The promotion repays the broker's costs, not the Spanish tax.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [*trade(order="A", day="10-01-2026", cost=2, tax=0.5), refund(amount=5)]

        fees, other = parse(tmp_path=tmp_path, rows=rows)

        assert fees == [Decimal(value="0.5")]
        assert other == 1

    def test_what_the_costs_cannot_absorb_is_reported_as_income(
        self,
        tmp_path: Path,
    ) -> None:
        """
        A refund over the costs charged leaves the rest to be reviewed.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        statement = parse_rows(
            tmp_path=tmp_path,
            rows=[*trade(order="A", day="10-01-2026", cost=2), refund(amount=5)],
        )

        assert fees_of(operations=statement.operations) == [Decimal(value=0)]
        assert [item.amount_eur for item in statement.other_income] == [
            Decimal(value=3)
        ]
        assert statement.other_income[0].date == date(year=2026, month=4, day=3)

    def test_a_refund_does_not_repay_costs_charged_after_it(
        self, tmp_path: Path
    ) -> None:
        """
        A refund repays what had been charged by its date, not what
        comes later.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            *trade(order="A", day="10-01-2026", cost=2),
            *trade(order="B", day="20-04-2026", cost=2),
            refund(amount=4),
        ]

        fees, other = parse(tmp_path=tmp_path, rows=rows)

        assert fees == [Decimal(value=0), Decimal(value=2)]
        assert other == 1

    def test_a_second_refund_continues_where_the_first_stopped(
        self, tmp_path: Path
    ) -> None:
        """
        Two refunds repay the costs one after the other, never the same
        twice.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            *trade(order="A", day="10-01-2026", cost=2),
            *trade(order="B", day="11-01-2026", cost=2),
            refund(amount=2, day="03-04-2026"),
            refund(amount=2, day="03-05-2026"),
        ]

        fees, other = parse(tmp_path=tmp_path, rows=rows)

        assert fees == [Decimal(value=0), Decimal(value=0)]
        assert other == 0

    def test_the_refund_is_noted_in_the_report(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        The adjustment is not silent. A warning names the refund and the
        articles it applies, so the report shows it as a notice.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [*trade(order="A", day="10-01-2026", cost=2), refund(amount=2)]

        with caplog.at_level(level=logging.WARNING):
            parse(tmp_path=tmp_path, rows=rows)

        assert "Promoción DEGIRO reembolso" in caplog.text
        assert "arts. 35.1.b y 35.2" in caplog.text

    def test_the_warning_tells_what_was_subtracted_and_what_is_left(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A refund of 5 EUR against 2 EUR of costs says that 2 EUR were
        subtracted from one cost row and that the other 3 EUR go to the
        other amounts credited, so the user can follow the adjustment.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [*trade(order="A", day="10-01-2026", cost=2), refund(amount=5)]

        with caplog.at_level(level=logging.WARNING):
            parse(tmp_path=tmp_path, rows=rows)

        assert "se han restado 2 EUR" in caplog.text
        assert "(1 cargo(s))" in caplog.text
        assert "Los 3 EUR restantes" in caplog.text

    def test_a_refund_with_no_cost_before_it_subtracts_nothing(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A refund credited before any order is charged has nothing to
        repay. The warning says so instead of claiming a subtraction,
        and the whole amount is left for the user to review.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [*trade(order="A", day="20-04-2026", cost=2), refund(amount=5)]

        with caplog.at_level(level=logging.WARNING):
            fees, other = parse(tmp_path=tmp_path, rows=rows)

        assert fees == [Decimal(value=2)]
        assert other == 1
        assert "no tiene costes de transacción anteriores" in caplog.text
        assert "se han restado" not in caplog.text

    def test_an_intraday_tax_refund_lowers_the_cost_of_its_purchase(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        Buy 20 shares for 902.40 EUR with 2 EUR of costs and 1.80 EUR
        of tax, sell them the same day for 907.60 EUR with 2 EUR of
        costs, and get the tax back the next day. The refunded tax was
        never paid, so the gain is 905.60 - 904.40 = 1.20 EUR and not
        a 0.60 EUR loss.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 20 Foo@45,12 EUR (ES0000000001)",
                currency="EUR",
                amount=-902.4,
                isin=ISIN,
                order_id="BUY",
                date_str="17-09-2026",
                time="09:47",
            ),
            account_row(
                description="Costes de transacción y/o externos de DEGIRO",
                currency="EUR",
                amount=-2.0,
                isin=ISIN,
                order_id="BUY",
                date_str="17-09-2026",
                time="09:47",
            ),
            account_row(
                description=TAX,
                currency="EUR",
                amount=-1.8,
                isin=ISIN,
                order_id="BUY",
                date_str="17-09-2026",
                time="09:47",
            ),
            account_row(
                description="Venta 20 Foo@45,38 EUR (ES0000000001)",
                currency="EUR",
                amount=907.6,
                isin=ISIN,
                order_id="SELL",
                date_str="17-09-2026",
                time="15:31",
            ),
            account_row(
                description="Costes de transacción y/o externos de DEGIRO",
                currency="EUR",
                amount=-2.0,
                isin=ISIN,
                order_id="SELL",
                date_str="17-09-2026",
                time="15:31",
            ),
            tax_refund(amount=1.8, day="18-09-2026"),
        ]

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        sales, _ = calculate_fifo(operations=statement.operations)

        assert fees_of(operations=statement.operations) == [
            Decimal(value=2),
            Decimal(value=2),
        ]
        assert sales[0].acquisition_cost == Decimal(value="904.40")
        assert sales[0].gain_loss == Decimal(value="1.20")
        assert "se ha restado del cargo que devuelve" in caplog.text
        assert "quedan fuera del informe" not in caplog.text

    def test_a_tax_refund_repays_the_charge_of_its_amount(self, tmp_path: Path) -> None:
        """
        With two purchases taxed 1.44 and 1.80 EUR, a refund of 1.44 EUR
        pays back the purchase it belongs to, the older one, and not the
        latest charge.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            *trade(order="A", day="05-05-2026", cost=2, tax=1.44),
            *trade(order="B", day="07-07-2026", cost=2, tax=1.8),
            tax_refund(amount=1.44, day="08-07-2026"),
        ]

        statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert fees_of(operations=statement.operations) == [
            Decimal(value=2),
            Decimal(value="3.80"),
        ]

    def test_a_tax_refund_without_a_charge_is_reported(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A refund of a tax that the statement never charged cannot be
        matched. It is left out with a warning, and no other cost is
        touched.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            *trade(order="A", day="10-01-2026", cost=2),
            tax_refund(amount=1.8, day="11-01-2026"),
        ]

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert fees_of(operations=statement.operations) == [Decimal(value=2)]
        assert "no tiene un cargo anterior del mismo importe" in caplog.text


def trade(order: str, day: str, *, cost: float, tax: float = 0.0) -> list[list[object]]:
    """
    Build the rows of a purchase: the trade, its transaction cost and a
    tax.

    Args:
        order: Order ID shared by the rows of the purchase.
        day: Date of the row in ``dd-mm-yyyy`` format.
        cost: Transaction cost charged by Degiro, positive.
        tax: Spanish transaction tax charged, positive. No tax row is
            written when it is zero.

    Returns:
        The rows of the purchase, ready for ``write_account_xlsx``.
    """

    rows = [
        account_row(
            description="Compra 10 Foo@10 EUR (ES0000000001)",
            currency="EUR",
            amount=-100.0,
            isin=ISIN,
            order_id=order,
            date_str=day,
        ),
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-cost,
            isin=ISIN,
            order_id=order,
            date_str=day,
        ),
    ]

    if tax:
        rows.append(
            account_row(
                description=TAX,
                currency="EUR",
                amount=-tax,
                isin=ISIN,
                order_id=order,
                date_str=day,
            )
        )

    return rows


def refund(amount: float, day: str = "03-04-2026") -> list[object]:
    """
    Build the refund row, which carries no order and no instrument.

    Args:
        amount: Amount refunded, positive.
        day: Date of the row in ``dd-mm-yyyy`` format.

    Returns:
        The twelve cell values of the refund row.
    """

    return account_row(description=REFUND, currency="EUR", amount=amount, date_str=day)


def tax_refund(amount: float, day: str) -> list[object]:
    """
    Build the refund of a Spanish Transaction Tax, which carries the
    instrument but no order.

    Args:
        amount: Amount refunded, positive.
        day: Date of the row in ``dd-mm-yyyy`` format.

    Returns:
        The twelve cell values of the refund row.
    """

    return account_row(
        description=TAX,
        currency="EUR",
        amount=amount,
        isin=ISIN,
        date_str=day,
        time="19:58",
    )


def fees_of(operations: Sequence[Operation]) -> list[Decimal]:
    """
    Return the fees of the operations in order, as positive amounts.

    Args:
        operations: Normalized operations of the statement.

    Returns:
        The fee of each operation, positive, in EUR.
    """

    return [abs(operation.fee_eur) for operation in operations]


def parse(tmp_path: Path, rows: list[list[object]]) -> tuple[list[Decimal], int]:
    """
    Parse the rows and return the fees charged and the other income
    found.

    Args:
        tmp_path: Temporary directory unique to the test.
        rows: Data rows, each with twelve cell values.

    Returns:
        The fee of each operation, positive, in EUR, and the number of
        other income entries of the statement.
    """

    statement = parse_rows(tmp_path=tmp_path, rows=rows)

    return fees_of(operations=statement.operations), len(statement.other_income)
