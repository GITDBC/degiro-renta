"""
Tests of the foreign assets of the account (securities cost, cash
balance and its average over the last quarter) and of the modelo 720
notices they raise.

Attributes:
    ISIN: ISIN of every synthetic operation.
"""

# Standard libraries
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Final

# 3pps
import pytest

# Own modules
from degiro_renta import (
    build_report_data,
    calculate_fifo,
    parse_account_xlsx,
)
from degiro_renta.calculation.foreign_assets import (
    average_balance,
    balance_on,
    build_foreign_assets,
)
from degiro_renta.constants.report import MODEL_720_CATEGORY
from degiro_renta.domain.foreign_assets import ForeignAssets
from degiro_renta.domain.operations import Operation
from degiro_renta.domain.report import ReportData
from degiro_renta.reporting.foreign_assets import foreign_assets_notices
from tests.conftest import (
    account_row,
    make_buy,
    make_sell,
    make_statement,
    render_report,
    write_account_xlsx,
)

ISIN: Final[str] = "IE0000000001"


class TestForeignAssets:
    """
    Tests of the measurement of the foreign assets and of their
    modelo 720 notices.
    """

    def test_balance_is_the_one_of_the_latest_day_with_a_row(self) -> None:
        """
        The balance of a day is that of the newest row on or before it.

        Returns:
            None.
        """

        entries = (
            (date(year=2026, month=3, day=2), Decimal(value=300)),
            (date(year=2026, month=3, day=2), Decimal(value=200)),
            (date(year=2026, month=3, day=1), Decimal(value=100)),
        )

        assert balance_on(
            entries=entries, day=date(year=2026, month=3, day=2)
        ) == Decimal(value=300)
        assert balance_on(
            entries=entries, day=date(year=2026, month=3, day=15)
        ) == Decimal(value=300)
        assert balance_on(
            entries=entries, day=date(year=2026, month=3, day=1)
        ) == Decimal(value=100)
        assert balance_on(
            entries=entries, day=date(year=2026, month=2, day=28)
        ) == Decimal(value=0)

    def test_balance_does_not_depend_on_the_order_of_the_days(self) -> None:
        """
        A statement listed oldest first gives the same balance.

        Returns:
            None.
        """

        entries = (
            (date(year=2026, month=3, day=1), Decimal(value=100)),
            (date(year=2026, month=3, day=2), Decimal(value=300)),
        )

        assert balance_on(
            entries=entries, day=date(year=2026, month=3, day=5)
        ) == Decimal(value=300)

    def test_average_balance_weights_every_day(self) -> None:
        """
        Four days, two at 100 and two at 300, average 200.

        Returns:
            None.
        """

        entries = (
            (date(year=2026, month=10, day=3), Decimal(value=300)),
            (date(year=2026, month=10, day=1), Decimal(value=100)),
        )

        assert average_balance(
            entries=entries,
            since=date(year=2026, month=10, day=1),
            until=date(year=2026, month=10, day=4),
        ) == Decimal(value=200)

    def test_cost_counts_only_what_is_still_open_at_year_end(self) -> None:
        """
        A sale consumes the oldest lot, and a purchase of the next year
        is out.

        Returns:
            None.
        """

        operations = [
            make_buy(
                day=date(year=2026, month=1, day=5),
                quantity=10,
                amount="-1000",
                isin=ISIN,
            ),
            make_buy(
                day=date(year=2026, month=2, day=5),
                quantity=10,
                amount="-3000",
                isin=ISIN,
            ),
            make_sell(
                day=date(year=2026, month=3, day=5),
                quantity=10,
                amount="1200",
                isin=ISIN,
            ),
            make_buy(
                day=date(year=2027, month=1, day=5),
                quantity=10,
                amount="-9000",
                isin=ISIN,
            ),
        ]
        statement = replace(
            make_statement(operations=operations),
            last_date=date(year=2027, month=1, day=5),
        )

        held = build_foreign_assets(statement=statement, year=2026)

        assert held.as_of == date(year=2026, month=12, day=31)
        assert held.securities_cost == Decimal(value=3000)

    def test_a_statement_that_ends_earlier_is_measured_on_its_last_day(self) -> None:
        """
        The date of reference is the last row when it comes before
        31 December.

        Returns:
            None.
        """

        statement = replace(
            make_statement(
                operations=[
                    make_buy(
                        day=date(year=2026, month=1, day=5),
                        quantity=10,
                        amount="-1000",
                        isin=ISIN,
                    )
                ]
            ),
            last_date=date(year=2026, month=11, day=13),
        )

        held = build_foreign_assets(statement=statement, year=2026)

        assert held.as_of == date(year=2026, month=11, day=13)

    def test_no_average_when_the_statement_ends_before_the_last_quarter(self) -> None:
        """
        There is no quarter to average before 1 October.

        Returns:
            None.
        """

        statement = replace(
            make_statement(
                operations=[
                    make_buy(
                        day=date(year=2026, month=1, day=5),
                        quantity=10,
                        amount="-1000",
                        isin=ISIN,
                    )
                ]
            ),
            last_date=date(year=2026, month=6, day=30),
        )

        assert build_foreign_assets(statement=statement, year=2026).cash_average is None

    def test_report_carries_cost_balance_and_average(self) -> None:
        """
        The report holds what the account has abroad.

        Returns:
            None.
        """

        report = with_balances(
            operations=[
                make_buy(
                    day=date(year=2026, month=1, day=5),
                    quantity=10,
                    amount="-1000",
                    isin=ISIN,
                )
            ],
            balances=(
                (date(year=2026, month=12, day=20), Decimal(value=400)),
                (date(year=2026, month=10, day=1), Decimal(value=100)),
            ),
            last_date=date(year=2026, month=12, day=31),
        )

        held = report.foreign_assets
        assert held is not None
        assert held.securities_cost == Decimal(value=1000)
        assert held.cash_balance == Decimal(value=400)
        # 80 days at 100 and 12 at 400, out of 92.
        assert held.cash_average is not None
        assert round(number=held.cash_average, ndigits=2) == Decimal(value="139.13")

    def test_nothing_is_said_under_half_the_limit(self) -> None:
        """
        Cost and cash under half the limit raise no note.

        Returns:
            None.
        """

        assert (
            notices_for(
                held=assets(cost="24999.99", cash="24999.99", average="24999.99")
            )
            == []
        )

    def test_nothing_is_said_without_assets(self) -> None:
        """
        A report with no exercise has nothing to note.

        Returns:
            None.
        """

        assert notices_for(held=None) == []

    def test_securities_near_the_limit_are_noted_in_yellow(self) -> None:
        """
        Half the limit reaches the note, which is not yet severe. The
        note says when a later year has to file again, which the
        statement cannot tell (arts. 42 bis.5 and 42 ter.5 RGGI).

        Returns:
            None.
        """

        data = replace(
            build_report_data(sales=[], statement=make_statement()),
            foreign_assets=assets(cost="30000", cash="0"),
            year=2026,
        )

        (notice,) = foreign_assets_notices(data=data)

        assert notice.category == MODEL_720_CATEGORY
        assert not notice.severe
        assert "30000.00" in notice.message
        assert "1 de enero al 31 de marzo de 2027" in notice.message
        assert "aumentado más de 20000.00 €" in notice.message

    @pytest.mark.parametrize(
        argnames=("cost", "severe"), argvalues=[("50000", False), ("50000.01", True)]
    )
    def test_only_what_exceeds_the_limit_is_severe(
        self, cost: str, severe: bool
    ) -> None:
        """
        The obligation is to exceed the limit, so reaching it stays
        yellow.

        Args:
            cost: Cost of the open positions, in decimal notation.
            severe: Whether the notice is expected to be severe.

        Returns:
            None.
        """

        data = replace(
            build_report_data(sales=[], statement=make_statement()),
            foreign_assets=assets(cost=cost, cash="0"),
            year=2026,
        )

        (notice,) = foreign_assets_notices(data=data)

        assert notice.severe is severe

    def test_cash_is_judged_by_the_higher_of_balance_and_average(self) -> None:
        """
        A low closing balance does not hide a high average of the
        quarter.

        Returns:
            None.
        """

        messages = notices_for(held=assets(cost="0", cash="100", average="60000"))

        assert len(messages) == 1
        assert messages[0].startswith("Cuenta:")
        assert "60000.00" in messages[0]

    def test_each_block_is_noted_on_its_own(self) -> None:
        """
        Securities and cash are separate blocks, each with its own note.

        Returns:
            None.
        """

        messages = notices_for(held=assets(cost="30000", cash="30000", average="30000"))

        assert [message.split(sep=":")[0] for message in messages] == [
            "Valores e IIC",
            "Cuenta",
        ]

    def test_the_real_report_prints_the_heading(self, tmp_path: Path) -> None:
        """
        A statement over half the limit prints the note under its
        heading.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1 TEST@40000 EUR (ES0000000001)",
                currency="EUR",
                amount="-40000",
                isin="ES0000000001",
                order_id="A1",
                date_str="05-01-2026",
            ),
        ]
        statement = parse_account_xlsx(
            path=write_account_xlsx(path=tmp_path / "Account.xlsx", rows=rows)
        )
        sales, _ = calculate_fifo(operations=statement.operations)
        data = build_report_data(sales=sales, statement=statement, year=2026)

        out = render_report(data=data)

        assert "Modelo 720" in out

    def test_foreign_currency_balances_are_not_the_cash(self, tmp_path: Path) -> None:
        """
        Only the balances stated in EUR are read.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            balance_row(
                description="flatex Deposit",
                balance="888",
                day="02-02-2026",
                currency="USD",
            ),
            balance_row(description="flatex Deposit", balance="500", day="01-02-2026"),
        ]

        statement = parse_account_xlsx(
            path=write_account_xlsx(path=tmp_path / "Account.xlsx", rows=rows)
        )

        assert statement.cash_balances == (
            (date(year=2026, month=2, day=1), Decimal(value=500)),
        )

    @pytest.mark.parametrize(
        argnames=("sweep_balance", "mirror_balance"),
        argvalues=[("1100", "500"), ("500", "-100")],
    )
    def test_neither_row_of_a_sweep_gives_the_cash(
        self, tmp_path: Path, sweep_balance: str, mirror_balance: str
    ) -> None:
        """
        Either row of the pair can carry the passing balance, so both
        are left out.

        The statement shows both layouts: the sweep row inflated and its
        mirror back to the cash, or the mirror below zero and the sweep
        back.

        Args:
            tmp_path: Temporary directory unique to the test.
            sweep_balance: Balance stated on the
                ``Degiro Cash Sweep Transfer`` row.
            mirror_balance: Balance stated on the mirror transfer row.

        Returns:
            None.
        """

        rows = [
            balance_row(
                description=(
                    "Transferir desde su Cuenta de Efectivo en flatexDEGIRO "
                    "Bank: 600 EUR"
                ),
                balance=mirror_balance,
                day="03-02-2026",
            ),
            balance_row(
                description="Degiro Cash Sweep Transfer",
                balance=sweep_balance,
                day="03-02-2026",
            ),
            balance_row(description="flatex Deposit", balance="500", day="01-02-2026"),
        ]

        statement = parse_account_xlsx(
            path=write_account_xlsx(path=tmp_path / "Account.xlsx", rows=rows)
        )

        assert statement.cash_balances == (
            (date(year=2026, month=2, day=1), Decimal(value=500)),
        )


def with_balances(
    operations: list[Operation],
    balances: tuple[tuple[date, Decimal], ...],
    last_date: date,
) -> ReportData:
    """
    Build the 2026 report of a statement with these operations and
    balances.

    Args:
        operations: Normalized operations of the statement.
        balances: Cash balances in EUR of the statement, as pairs of
            date and amount, newest first.
        last_date: Date of the most recent row of the statement.

    Returns:
        The report data of the 2026 exercise.
    """

    statement = replace(
        make_statement(operations=operations),
        cash_balances=balances,
        last_date=last_date,
    )
    sales, _ = calculate_fifo(operations=statement.operations)

    return build_report_data(sales=sales, statement=statement, year=2026)


def assets(cost: str, cash: str, average: str | None = None) -> ForeignAssets:
    """
    Build the assets of a statement that ends on 31 December 2026.

    Args:
        cost: Cost of the open positions, in decimal notation.
        cash: Cash balance in EUR, in decimal notation.
        average: Average cash balance of the last quarter, in decimal
            notation, or ``None`` when there is no quarter to average.

    Returns:
        The foreign assets on 31 December 2026.
    """

    return ForeignAssets(
        as_of=date(year=2026, month=12, day=31),
        securities_cost=Decimal(value=cost),
        cash_balance=Decimal(value=cash),
        cash_average=None if average is None else Decimal(value=average),
    )


def notices_for(held: ForeignAssets | None) -> list[str]:
    """
    Collect the messages the report raises for the assets.

    Args:
        held: Foreign assets of the exercise, or ``None`` when the
            report has no exercise.

    Returns:
        The messages of the modelo 720 notices, in order.
    """

    data = replace(
        build_report_data(sales=[], statement=make_statement()),
        foreign_assets=held,
        year=2026,
    )

    return [item.message for item in foreign_assets_notices(data=data)]


def balance_row(
    description: str, balance: str, day: str, *, currency: str = "EUR"
) -> list[object]:
    """
    Build a row with no instrument that states a balance.

    Args:
        description: Description of the account-statement row
            (column 5).
        balance: Balance the row states (column 10), in decimal
            notation.
        day: Date of the row in ``dd-mm-yyyy`` format.
        currency: Currency of the variation and of the balance.

    Returns:
        Twelve cell values ready to append to a worksheet.
    """

    row = account_row(
        description=description, currency=currency, amount="0", date_str=day
    )
    row[4] = None
    row[9] = currency
    row[10] = balance

    return row
