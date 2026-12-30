"""
Tests of how the exercises of a multi-year statement relate to each
other, from losses carried forward to the choice of the exercise.
"""

# Standard libraries
import logging
from datetime import date
from decimal import Decimal

# 3pps
import pytest

# Own modules
from degiro_renta import calculate_fifo
from degiro_renta.calculation.currency import calculate_currency_gains
from degiro_renta.calculation.report_data import activity_years, build_report_data
from degiro_renta.domain.currency import CurrencyConversion
from degiro_renta.domain.income import DividendIncome
from degiro_renta.domain.operations import OperationType
from tests.conftest import (
    make_operation,
    make_sale,
    make_statement,
    render_report,
)


class TestFiscalYears:
    """
    Tests of the exercise reports built from a multi-year history,
    covering losses carried forward and their expiry, FIFO costs across
    years, the default exercise, the foreign tax credit and currency
    gains.
    """

    def test_a_loss_offsets_the_gains_of_the_following_exercise(self) -> None:
        """
        A 2023 capital-gains loss reduces the 2024 gain (art. 49 LIRPF).

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2023,
                gain_loss="-1000.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="1000.00",
            ),
            make_sale(
                year=2024,
                gain_loss="1500.00",
                month=3,
                day=1,
                isin="IE0000000002",
                product="B",
                quantity=10,
                acquisition_cost="500.00",
            ),
        ]

        report = build_report_data(sales=sales, statement=make_statement(), year=2024)

        assert report.savings_base.prior_gains_losses_applied == Decimal(value="1000")
        assert report.savings_base.total == Decimal(value="500")
        assert report.loss_carryforward == ()

    def test_a_loss_expires_after_the_four_exercises_that_follow(self) -> None:
        """
        A loss from 2020 cannot be offset in 2025. The window is four
        years.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2020,
                gain_loss="-1000.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="1000.00",
            ),
            make_sale(
                year=2025,
                gain_loss="1500.00",
                month=3,
                day=1,
                isin="IE0000000002",
                product="B",
                quantity=10,
                acquisition_cost="500.00",
            ),
        ]

        report = build_report_data(sales=sales, statement=make_statement(), year=2025)

        assert report.savings_base.prior_gains_losses_applied == Decimal(value="0")
        assert report.savings_base.total == Decimal(value="1500")

    def test_an_unused_loss_is_listed_with_its_expiry(self) -> None:
        """
        A loss left after its exercise is reported with the last year to
        use it.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2023,
                gain_loss="-1000.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="1000.00",
            ),
        ]

        report = build_report_data(sales=sales, statement=make_statement(), year=2023)

        assert len(report.loss_carryforward) == 1
        assert report.loss_carryforward[0].origin_year == 2023
        assert report.loss_carryforward[0].amount_eur == Decimal(value="1000")
        assert report.loss_carryforward[0].expires_after == 2027

    def test_a_purchase_in_2026_sold_in_2028_keeps_its_cost(self) -> None:
        """
        FIFO runs over the whole history, so the 2028 sale carries the
        2026 cost.

        Returns:
            None.
        """

        operations = [
            make_operation(
                day=date(year=2026, month=3, day=1),
                operation_type=OperationType.BUY,
                quantity=10,
                amount="-1000",
                isin="IE0000000001",
                product="A",
            ),
            make_operation(
                day=date(year=2028, month=5, day=1),
                operation_type=OperationType.SELL,
                quantity=10,
                amount="1500",
                isin="IE0000000001",
                product="A",
            ),
        ]
        sales, _ = calculate_fifo(operations=operations)
        statement = make_statement(operations=operations)

        report_2028 = build_report_data(sales=sales, statement=statement, year=2028)

        assert report_2028.savings_base.capital_gains == Decimal(value="500")
        assert report_2028.sales[0].acquisition_cost == Decimal(value="1000.00")

    def test_the_last_exercise_with_activity_is_the_default(self) -> None:
        """
        Without an explicit year the report is for the last exercise
        with movements.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2024,
                gain_loss="100.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="100.00",
            ),
            make_sale(
                year=2026,
                gain_loss="200.00",
                month=3,
                day=1,
                isin="IE0000000002",
                product="B",
                quantity=10,
                acquisition_cost="100.00",
            ),
        ]

        report = build_report_data(sales=sales, statement=make_statement())

        assert report.year == 2026
        assert activity_years(sales=sales, statement=make_statement()) == [2024, 2026]

    def test_an_exercise_without_activity_is_refused(self) -> None:
        """
        Asking for an exercise with no movements gives a clear error.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2026,
                gain_loss="100.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="100.00",
            ),
        ]

        with pytest.raises(
            expected_exception=ValueError, match="No hay actividad en el ejercicio 2025"
        ):
            build_report_data(sales=sales, statement=make_statement(), year=2025)

    def test_a_us_dividend_is_deducted_up_to_the_treaty_cap(self) -> None:
        """
        The US withholding above 15% is not deductible and is
        reclaimable.

        Base 1100 EUR at 19% gives a quota of 209 EUR. The 100 EUR
        dividend is a share of 100/1100 of it, which is 19 EUR. The
        lower of that limit and the 15 EUR creditable within the cap is
        deducted, and the report gives it in box 0588.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2026,
                gain_loss="1000.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="1000.00",
            ),
        ]
        dividend = DividendIncome(
            date=date(year=2026, month=6, day=1),
            isin="US0000000011",
            product="BAZ INC",
            gross_eur=Decimal(value="100"),
            withholding_eur=Decimal(value="30"),
            domestic=False,
        )
        statement = make_statement(dividends=[dividend])

        report = build_report_data(sales=sales, statement=statement)

        assert report.savings_base.total == Decimal(value="1100")
        assert report.foreign_deduction == Decimal(value="15.00")
        assert report.foreign_excess == Decimal(value="15.00")
        assert report.foreign_unused_limit == Decimal(value="0.00")

        out = render_report(data=report)
        box_line = next(line for line in out.splitlines() if "│ 0588 " in line)

        assert "15.00" in box_line

    def test_a_currency_round_trip_yields_its_gain(self) -> None:
        """
        Buying 1200 USD for 1000 EUR and selling them for 1100 EUR gains
        100 EUR.

        Returns:
            None.
        """

        conversions = (
            CurrencyConversion(
                date=date(year=2026, month=1, day=10),
                time="10:00",
                eur_amount=Decimal(value="-1000"),
                foreign_amount=Decimal(value="1200"),
                foreign_currency="USD",
            ),
            CurrencyConversion(
                date=date(year=2026, month=3, day=10),
                time="10:00",
                eur_amount=Decimal(value="1100"),
                foreign_amount=Decimal(value="-1200"),
                foreign_currency="USD",
            ),
        )

        gains = calculate_currency_gains(conversions=conversions)

        assert len(gains) == 1
        assert gains[0].gain_eur == Decimal(value="100.00")
        assert gains[0].cost_eur == Decimal(value="1000.00")

    def test_a_disposal_without_a_known_cost_is_skipped(self) -> None:
        """
        Units never bought in the statement have no cost, so no gain is
        invented.

        Returns:
            None.
        """

        conversions = (
            CurrencyConversion(
                date=date(year=2026, month=1, day=10),
                time="10:00",
                eur_amount=Decimal(value="1100"),
                foreign_amount=Decimal(value="-1200"),
                foreign_currency="USD",
            ),
        )

        assert calculate_currency_gains(conversions=conversions) == ()

    def test_a_disposal_partly_without_cost_keeps_the_gain_of_the_rest(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        Buying 1100 USD for 1000 EUR and then selling 1200 USD for 1200
        EUR gains 100 EUR on the 1100 units with a cost. The 100 units
        bought outside the statement are left out with a warning, and
        their share of the euros received is not counted.

        Args:
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        conversions = (
            CurrencyConversion(
                date=date(year=2026, month=1, day=10),
                time="10:00",
                eur_amount=Decimal(value="-1000"),
                foreign_amount=Decimal(value="1100"),
                foreign_currency="USD",
            ),
            CurrencyConversion(
                date=date(year=2026, month=3, day=10),
                time="10:00",
                eur_amount=Decimal(value="1200"),
                foreign_amount=Decimal(value="-1200"),
                foreign_currency="USD",
            ),
        )

        with caplog.at_level(level=logging.WARNING):
            gains = calculate_currency_gains(conversions=conversions)

        assert len(gains) == 1
        assert gains[0].units == Decimal(value="1100")
        assert gains[0].proceeds_eur == Decimal(value="1100.00")
        assert gains[0].cost_eur == Decimal(value="1000.00")
        assert gains[0].gain_eur == Decimal(value="100.00")
        assert "100 unidades no tienen coste de compra" in caplog.text

    def test_later_disposals_take_the_lots_left_after_a_partial_one(self) -> None:
        """
        A disposal consumes its lots FIFO even when it is only partly
        covered, so a second purchase of the currency serves only the
        disposals that come after it.

        Returns:
            None.
        """

        conversions = (
            CurrencyConversion(
                date=date(year=2026, month=1, day=10),
                time="10:00",
                eur_amount=Decimal(value="-500"),
                foreign_amount=Decimal(value="600"),
                foreign_currency="USD",
            ),
            CurrencyConversion(
                date=date(year=2026, month=2, day=10),
                time="10:00",
                eur_amount=Decimal(value="700"),
                foreign_amount=Decimal(value="-700"),
                foreign_currency="USD",
            ),
            CurrencyConversion(
                date=date(year=2026, month=3, day=10),
                time="10:00",
                eur_amount=Decimal(value="-800"),
                foreign_amount=Decimal(value="1000"),
                foreign_currency="USD",
            ),
            CurrencyConversion(
                date=date(year=2026, month=4, day=10),
                time="10:00",
                eur_amount=Decimal(value="900"),
                foreign_amount=Decimal(value="-1000"),
                foreign_currency="USD",
            ),
        )

        gains = calculate_currency_gains(conversions=conversions)

        assert [gain.units for gain in gains] == [
            Decimal(value="600"),
            Decimal(value="1000"),
        ]
        assert [gain.gain_eur for gain in gains] == [
            Decimal(value="100.00"),
            Decimal(value="100.00"),
        ]
