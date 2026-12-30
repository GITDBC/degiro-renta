"""
Tests of compliance with the worked cases of the Manual práctico de
Renta, the LIRPF and the binding consultations of the DGT.

Attributes:
    ETP_ISIN: ISIN of the exchange-traded product listed in
        ``DEBT_SECURITY_ISINS``, a debt security whose result is
        capital income of art. 25.2.b LIRPF.
"""

# Standard libraries
from datetime import date
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta import build_report_data, calculate_fifo
from degiro_renta.calculation.double_taxation import calculate_foreign_credit
from degiro_renta.calculation.savings_base import integrate_savings_base
from degiro_renta.domain.income import DividendIncome
from degiro_renta.domain.operations import UnvaluedOperation
from degiro_renta.domain.savings import BalanceKind, LossCarryforward
from tests.conftest import (
    make_buy,
    make_sale,
    make_sell,
    make_statement,
    render_report,
    table_rows,
    wash_sales_of,
)

ETP_ISIN: Final[str] = "XS2940466316"


class TestCompliance:
    """
    Tests of the savings-base integration, the foreign tax credit, the
    debt securities and the two-month rule against the official worked
    cases.
    """

    def test_the_manual_worked_example_of_chapter_12(self) -> None:
        """
        Reproduce the savings-base case of the Manual práctico de Renta
        2025.

        Capital income -800, gains 4000, pending gains losses of 700
        (2021) and 2100 (2022), pending negative capital income of 500
        (2021). The manual offsets the -800 against the gains within the
        25% limit of 1000, then the 2800 of pending losses, and then 200
        of the pending capital income, the rest of the shared limit. The
        base is 200. The other 300 of 2021 reach the end of their four
        years in 2025, so nothing is left pending.

        Returns:
            None.
        """

        pending = (
            LossCarryforward(
                origin_year=2021,
                amount_eur=Decimal(value="700"),
                expires_after=2025,
                kind=BalanceKind.GAINS,
            ),
            LossCarryforward(
                origin_year=2021,
                amount_eur=Decimal(value="500"),
                expires_after=2025,
                kind=BalanceKind.CAPITAL_INCOME,
            ),
            LossCarryforward(
                origin_year=2022,
                amount_eur=Decimal(value="2100"),
                expires_after=2026,
                kind=BalanceKind.GAINS,
            ),
        )

        savings, left = integrate_savings_base(
            year=2025,
            capital_gains=Decimal(value="4000"),
            dividend_income=Decimal(value=0),
            debt_income=Decimal(value="-800"),
            pending=pending,
        )

        assert savings.capital_income_offset == Decimal(value="800")
        assert savings.prior_gains_losses_applied == Decimal(value="2800")
        assert savings.prior_capital_income_applied == Decimal(value="200.00")
        assert savings.total == Decimal(value="200.00")
        assert left == ()

    def test_earlier_losses_offset_capital_income_within_25_percent(self) -> None:
        """
        A pending capital-gains loss also offsets dividends, up to 25%.

        A 1000 EUR loss of 2024 meets 400 EUR of dividends and no gain
        in 2025. 100 EUR is offset, so the base is 300 and 900 stay
        pending.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2024,
                gain_loss="-1000.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="1000.00",
            )
        ]
        dividend = DividendIncome(
            date=date(year=2025, month=6, day=1),
            isin="ES0000000009",
            product="B",
            gross_eur=Decimal(value="400"),
            withholding_eur=Decimal(value="76"),
            domestic=True,
        )

        report = build_report_data(
            sales=sales, statement=make_statement(dividends=[dividend]), year=2025
        )

        assert report.savings_base.total == Decimal(value="300.00")
        assert report.loss_carryforward[0].amount_eur == Decimal(value="900.00")

    def test_the_25_percent_limit_is_shared_with_the_year_loss(self) -> None:
        """
        The year's own loss and the pending ones share one 25% limit.

        A loss of 50 EUR in the year takes 25 of the 25 EUR that 100 EUR
        of dividends allow, so the pending 1000 EUR get nothing this
        year.

        Returns:
            None.
        """

        savings, left = integrate_savings_base(
            year=2025,
            capital_gains=Decimal(value="-50"),
            dividend_income=Decimal(value="100"),
            pending=(
                LossCarryforward(
                    origin_year=2024,
                    amount_eur=Decimal(value="1000"),
                    expires_after=2028,
                ),
            ),
        )

        assert savings.total == Decimal(value="75.00")
        assert savings.prior_gains_losses_applied == Decimal(value=0)
        assert sorted(entry.amount_eur for entry in left) == [
            Decimal(value="25.00"),
            Decimal(value="1000"),
        ]

    def test_the_savings_base_table_adds_up(self) -> None:
        """
        The savings-base table shows the gains of the year, the earlier
        losses and the base they leave.

        Gains of 1500 in 2025 minus the 1000 pending from 2024 give 500.
        The table shows the 1500 of the year, not the balance after the
        offset.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2024,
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

        out = render_report(
            data=build_report_data(sales=sales, statement=make_statement(), year=2025)
        )

        rows = table_rows(out=out)

        assert rows["Ganancias y pérdidas patrimoniales del ejercicio"] == "1500.00"
        assert rows["Pérdidas patrimoniales de ejercicios anteriores (art. 49)"] == (
            "-1000.00"
        )
        assert rows["BASE DEL AHORRO"] == "500.00"

    def test_an_excluded_isin_is_reported_in_every_exercise(self) -> None:
        """
        An unvalued trade excludes the whole history of its ISIN.

        So the report data of every exercise carries the exclusion, not
        only the one of the unvalued trade.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2026,
                gain_loss="10.00",
                month=3,
                day=1,
                isin="IE0000000001",
                product="A",
                quantity=10,
                acquisition_cost="100.00",
            )
        ]
        unvalued = (
            UnvaluedOperation(
                date=date(year=2025, month=3, day=1),
                isin="US0000000001",
                description="Compra 10",
                amount=Decimal(value="-100"),
                currency="USD",
            ),
        )

        report = build_report_data(
            sales=sales,
            statement=make_statement(unvalued_operations=unvalued),
            year=2026,
        )

        assert report.unvalued_operations == unvalued

    def test_an_unknown_country_is_capped_at_15_percent_and_flagged(self) -> None:
        """
        A German dividend with 26.375% withheld is credited only up to
        the default 15% cap, the 11.38 EUR above it are reclaimable, and
        Germany is listed as an unverified country.

        Returns:
            None.
        """

        dividend = DividendIncome(
            date=date(year=2026, month=6, day=1),
            isin="DE0000000011",
            product="QUX AG",
            gross_eur=Decimal(value="100"),
            withholding_eur=Decimal(value="26.375"),
            domestic=False,
        )

        credit = calculate_foreign_credit(
            dividends=[dividend],
            quota=Decimal(value="950"),
            savings_total=Decimal(value="5000"),
        )

        assert credit.creditable == Decimal(value="15.00")
        assert credit.deduction == Decimal(value="15.00")
        assert credit.excess == Decimal(value="11.38")
        assert credit.unverified_countries == ("DE",)

    def test_the_average_rate_is_expressed_with_two_decimals(self) -> None:
        """
        The limit uses the average effective rate cut to two decimals,
        without rounding, as the worked example of chapter 18 of the
        manual does.

        A quota of 1000 over a base of 10300 is 9.7087...%, taken as
        9.70%, so 1000 EUR taxed abroad allow 97.00 EUR, not the 97.10
        of the rounded rate. The 150 EUR creditable within the cap
        exceed that limit, so the limit is what is deducted.

        Returns:
            None.
        """

        dividend = DividendIncome(
            date=date(year=2026, month=6, day=1),
            isin="US0000000011",
            product="BAZ INC",
            gross_eur=Decimal(value="1000"),
            withholding_eur=Decimal(value="150"),
            domestic=False,
        )

        credit = calculate_foreign_credit(
            dividends=[dividend],
            quota=Decimal(value="1000"),
            savings_total=Decimal(value="10300"),
        )

        assert credit.creditable == Decimal(value="150.00")
        assert credit.deduction == Decimal(value="97.00")
        assert credit.unused_limit == Decimal(value="53.00")
        assert credit.unverified_countries == ()

    def test_a_debt_security_goes_to_capital_income(self) -> None:
        """
        The result of selling the ETP is capital income of
        art. 25.2.b LIRPF.

        A 500 EUR gain on it joins the dividends block, not the gains
        block, so it is absent from the capital-gains total, and the
        report gives it in box 0031 of the section B.

        Returns:
            None.
        """

        operations = [
            make_buy(
                day=date(year=2026, month=1, day=10),
                quantity=10,
                amount="-1000",
                isin=ETP_ISIN,
            ),
            make_sell(
                day=date(year=2026, month=6, day=10),
                quantity=10,
                amount="1500",
                isin=ETP_ISIN,
            ),
        ]
        sales, _ = calculate_fifo(operations=operations)

        report = build_report_data(
            sales=sales, statement=make_statement(operations=operations)
        )

        assert report.savings_base.capital_gains == Decimal(value=0)
        assert report.savings_base.debt_income == Decimal(value="500")
        assert report.savings_base.total == Decimal(value="500")
        assert report.sales == ()
        assert len(report.debt_sales) == 1

        out = " ".join(render_report(data=report).split())

        assert "Transmisión de activos financieros (art. 25.2.b LIRPF)" in out
        box_line = next(
            line
            for line in render_report(data=report).splitlines()
            if "│ 0031 " in line
        )
        assert "500.00" in box_line

    def test_a_debt_security_loss_offsets_gains_up_to_25_percent(self) -> None:
        """
        A loss on the ETP is negative capital income, which offsets 25%
        of the gains at most.

        1000 EUR of losses on it against 2000 EUR of gains offset 500;
        the other 500 carry forward as negative capital income.

        Returns:
            None.
        """

        operations = [
            make_buy(
                day=date(year=2026, month=1, day=10),
                quantity=10,
                amount="-2000",
                isin=ETP_ISIN,
            ),
            make_sell(
                day=date(year=2026, month=6, day=10),
                quantity=10,
                amount="1000",
                isin=ETP_ISIN,
            ),
            make_buy(
                day=date(year=2026, month=1, day=10),
                quantity=10,
                amount="-1000",
                isin="IE0000000001",
            ),
            make_sell(
                day=date(year=2026, month=6, day=10),
                quantity=10,
                amount="3000",
                isin="IE0000000001",
            ),
        ]
        operations.sort(key=lambda item: item.date)
        sales, _ = calculate_fifo(operations=operations)

        report = build_report_data(
            sales=sales, statement=make_statement(operations=operations)
        )

        assert report.savings_base.total == Decimal(value="1500.00")
        assert report.loss_carryforward[0].kind is BalanceKind.CAPITAL_INCOME
        assert report.loss_carryforward[0].amount_eur == Decimal(value="500.00")

    def test_a_deferred_loss_is_released_by_the_units_of_a_definitive_sale(
        self,
    ) -> None:
        """
        A definitive sale frees the deferred loss whichever units it
        sells.

        100 units held since 2025 and 50 bought in March 2026; 50 sold
        at a loss in April with a repurchase on 20 April. The sale of 50
        units in September has no purchase near it, so it is definitive.
        It frees the loss of the 50 units deferred, though FIFO sold the
        oldest units and not the repurchased ones (DGT V0913-08,
        V0754-26).

        Returns:
            None.
        """

        isin = "ES0000000001"
        operations = [
            make_buy(
                day=date(year=2025, month=1, day=10),
                quantity=100,
                amount="-1000",
                isin=isin,
            ),
            make_buy(
                day=date(year=2026, month=3, day=1),
                quantity=50,
                amount="-600",
                isin=isin,
            ),
            make_sell(
                day=date(year=2026, month=4, day=1),
                quantity=50,
                amount="400",
                isin=isin,
            ),
            make_buy(
                day=date(year=2026, month=4, day=20),
                quantity=50,
                amount="-400",
                isin=isin,
            ),
            make_sell(
                day=date(year=2026, month=9, day=1),
                quantity=50,
                amount="500",
                isin=isin,
            ),
            make_sell(
                day=date(year=2026, month=12, day=1),
                quantity=100,
                amount="1000",
                isin=isin,
            ),
        ]
        result = wash_sales_of(operations=operations)

        assert len(result.deferrals) == 1
        assert result.deferrals[0].deferred_eur == Decimal(value="-100.00")
        assert [release.release_date for release in result.releases] == [
            date(year=2026, month=9, day=1)
        ]
        assert result.releases[0].released_eur == Decimal(value="-100.00")
        assert result.pending == ()

    def test_a_sale_with_a_repurchase_frees_only_its_definitive_units(self) -> None:
        """
        Only the units the sale does not repurchase free the pending
        loss.

        The loss of 10 units is deferred in January. The sale of 25
        units in June has 5 bought back on 1 July, so 20 are definitive.
        The 10 pending units are freed.

        Returns:
            None.
        """

        isin = "ES0000000001"
        operations = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-100",
                isin=isin,
            ),
            make_buy(
                day=date(year=2026, month=1, day=15),
                quantity=10,
                amount="-100",
                isin=isin,
            ),
            make_sell(
                day=date(year=2026, month=1, day=20),
                quantity=10,
                amount="50",
                isin=isin,
            ),
            make_buy(
                day=date(year=2026, month=2, day=1),
                quantity=10,
                amount="-60",
                isin=isin,
            ),
            make_buy(
                day=date(year=2026, month=6, day=1), quantity=5, amount="-50", isin=isin
            ),
            make_sell(
                day=date(year=2026, month=6, day=10),
                quantity=25,
                amount="250",
                isin=isin,
            ),
            make_buy(
                day=date(year=2026, month=7, day=1), quantity=5, amount="-50", isin=isin
            ),
        ]
        result = wash_sales_of(operations=operations)

        assert result.deferrals[0].deferred_eur == Decimal(value="-50.00")
        assert [(r.release_date, r.units) for r in result.releases] == [
            (date(year=2026, month=6, day=10), 10)
        ]
        assert result.releases[0].released_eur == Decimal(value="-50.00")
