"""
Tests of the two-month windows the statement does not reach, of the
collector that turns log warnings into notices, of how the notices
are printed and of the summary table of the report.

Attributes:
    ISIN: ISIN of every synthetic operation.
    BUY: Purchase of 10 units for 1000 EUR on 5 January 2026.
    SELL_AT_LOSS: Sale of the 10 units for 800 EUR on 10 March 2026, a
        200 EUR loss whose two-month window runs until 10 May.
"""

# Standard libraries
import io
import logging
from datetime import date
from decimal import Decimal
from typing import Final

# 3pps
import pytest
from rich.console import Console

# Own modules
from degiro_renta import build_report_data, calculate_fifo, print_report
from degiro_renta.calculation.wash_sale import uncovered_windows
from degiro_renta.cli import collect_notices
from degiro_renta.constants.report import (
    OTHER_INCOME_CATEGORY,
    PACKAGE_LOGGER,
    WASH_SALE_CATEGORY,
)
from degiro_renta.domain.income import OtherIncome
from degiro_renta.domain.money import percentage_of
from degiro_renta.domain.operations import (
    Operation,
)
from degiro_renta.reporting.helpers import Notice
from degiro_renta.reporting.income import other_income_notices
from degiro_renta.reporting.tax_report import print_notices
from degiro_renta.reporting.wash_sale import wash_sale_notices
from tests.conftest import (
    make_buy,
    make_console,
    make_dividend,
    make_sale,
    make_sell,
    make_statement,
    render_report,
    report_for,
    table_rows,
)

ISIN: Final[str] = "IE0000000001"

BUY: Final[Operation] = make_buy(
    day=date(year=2026, month=1, day=5), quantity=10, amount="-1000", isin=ISIN
)

SELL_AT_LOSS: Final[Operation] = make_sell(
    day=date(year=2026, month=3, day=10), quantity=10, amount="800", isin=ISIN
)


class TestNotices:
    """
    Tests of the notices the report raises and of the summary table.
    """

    def test_a_loss_with_its_window_still_open_is_noted(self) -> None:
        """
        A loss whose window outlasts the statement says so.

        Returns:
            None.
        """

        report = report_for(
            operations=[BUY, SELL_AT_LOSS], last_date=date(year=2026, month=4, day=1)
        )

        assert [item.loss_eur for item in report.wash_sale.uncovered] == [
            Decimal(value="-200")
        ]
        assert report.wash_sale.uncovered[0].window_end == date(
            year=2026, month=5, day=10
        )

    def test_a_window_the_statement_covers_is_not_noted(self) -> None:
        """
        A statement that reaches the end of the window leaves nothing
        open.

        Returns:
            None.
        """

        report = report_for(
            operations=[BUY, SELL_AT_LOSS], last_date=date(year=2026, month=5, day=10)
        )

        assert report.wash_sale.uncovered == ()

    def test_a_gain_is_never_noted(self) -> None:
        """
        Only a loss can be deferred, so a gain has no window to warn
        about.

        Returns:
            None.
        """

        report = report_for(
            operations=[
                BUY,
                make_sell(
                    day=date(year=2026, month=3, day=10),
                    quantity=10,
                    amount="1500",
                    isin=ISIN,
                ),
            ],
            last_date=date(year=2026, month=4, day=1),
        )

        assert report.wash_sale.uncovered == ()

    def test_a_statement_with_no_date_notes_nothing(self) -> None:
        """
        Without a last date there is nothing to compare the window with.

        Returns:
            None.
        """

        sales, _ = calculate_fifo(operations=[BUY, SELL_AT_LOSS])

        assert uncovered_windows(sales=sales, deferrals=(), last_date=None) == ()

    def test_a_loss_already_deferred_is_not_noted(self) -> None:
        """
        A loss the rule already deferred in full cannot be deferred
        again.

        Returns:
            None.
        """

        repurchase = make_buy(
            day=date(year=2026, month=3, day=20), quantity=10, amount="-800", isin=ISIN
        )

        report = report_for(
            operations=[BUY, SELL_AT_LOSS, repurchase],
            last_date=date(year=2026, month=4, day=1),
        )

        assert report.wash_sale.deferrals[0].deferred_eur == Decimal(value="-200.00")
        assert report.wash_sale.uncovered == ()

    def test_only_the_part_still_imputed_is_noted(self) -> None:
        """
        With 4 of 10 units repurchased, 80 is deferred and 120 stays
        open.

        Returns:
            None.
        """

        repurchase = make_buy(
            day=date(year=2026, month=3, day=20), quantity=4, amount="-320", isin=ISIN
        )

        report = report_for(
            operations=[BUY, SELL_AT_LOSS, repurchase],
            last_date=date(year=2026, month=4, day=1),
        )

        assert report.wash_sale.deferrals[0].deferred_eur == Decimal(value="-80.00")
        assert [item.loss_eur for item in report.wash_sale.uncovered] == [
            Decimal(value="-120.00")
        ]

    def test_the_wash_sale_notice_names_the_loss_and_the_window(self) -> None:
        """
        The note carries the loss, the ISIN and the date the window
        ends.

        Returns:
            None.
        """

        report = report_for(
            operations=[BUY, SELL_AT_LOSS], last_date=date(year=2026, month=4, day=1)
        )

        notices = wash_sale_notices(data=report)

        assert len(notices) == 1
        assert notices[0].category == WASH_SALE_CATEGORY
        assert "-200.00 EUR" in notices[0].message
        assert ISIN in notices[0].message
        assert "10-05-2026" in notices[0].message
        assert (
            wash_sale_notices(
                data=report_for(
                    operations=[BUY], last_date=date(year=2026, month=4, day=1)
                )
            )
            == []
        )

    def test_a_pending_loss_that_outlasts_its_units_is_noted(self) -> None:
        """
        Sell 10 units at a 200 EUR loss and buy them back, then sell the
        repurchased units at a loss and buy 10 again. Both losses stay
        deferred, so 20 units are pending while only 10 are held. No
        source says what happens to that loss, so the report says so.

        Returns:
            None.
        """

        operations = [
            BUY,
            SELL_AT_LOSS,
            make_buy(
                day=date(year=2026, month=3, day=20),
                quantity=10,
                amount="-850",
                isin=ISIN,
            ),
            make_sell(
                day=date(year=2026, month=4, day=1),
                quantity=10,
                amount="700",
                isin=ISIN,
            ),
            make_buy(
                day=date(year=2026, month=5, day=1),
                quantity=10,
                amount="-720",
                isin=ISIN,
            ),
        ]

        report = report_for(
            operations=operations, last_date=date(year=2026, month=12, day=31)
        )
        notices = wash_sale_notices(data=report)

        assert [(p.units, p.units_held) for p in report.wash_sale.pending] == [(20, 10)]
        assert len(notices) == 1
        assert notices[0].category == WASH_SALE_CATEGORY
        assert "corresponde a 20 uds." in notices[0].message
        assert "solo quedan 10 en cartera" in notices[0].message

    def test_a_pending_loss_backed_by_its_units_is_not_noted(self) -> None:
        """
        A loss deferred by a repurchase that is still held is the normal
        case of the rule. It is listed as pending in its section and
        raises no note.

        Returns:
            None.
        """

        operations = [
            BUY,
            SELL_AT_LOSS,
            make_buy(
                day=date(year=2026, month=3, day=20),
                quantity=10,
                amount="-850",
                isin=ISIN,
            ),
        ]

        report = report_for(
            operations=operations, last_date=date(year=2026, month=12, day=31)
        )

        assert [(p.units, p.units_held) for p in report.wash_sale.pending] == [(10, 10)]
        assert wash_sale_notices(data=report) == []

    def test_units_sold_after_the_exercise_do_not_count_against_it(self) -> None:
        """
        The units held are measured at the close of the exercise.
        Selling the repurchased units in the next year is a later event,
        so the 2026 report raises no note for it.

        Returns:
            None.
        """

        operations = [
            BUY,
            SELL_AT_LOSS,
            make_buy(
                day=date(year=2026, month=3, day=20),
                quantity=10,
                amount="-850",
                isin=ISIN,
            ),
            make_sell(
                day=date(year=2027, month=2, day=1),
                quantity=10,
                amount="900",
                isin=ISIN,
            ),
        ]

        report = report_for(
            operations=operations, last_date=date(year=2027, month=6, day=30)
        )

        assert [(p.units, p.units_held) for p in report.wash_sale.pending] == [(10, 10)]
        assert wash_sale_notices(data=report) == []

    def test_the_other_income_notice_appears_only_with_such_income(self) -> None:
        """
        The promotions note is raised when there is a promotion, not
        before.

        Returns:
            None.
        """

        promotion = OtherIncome(
            date=date(year=2026, month=4, day=3),
            description="Promoción",
            amount_eur=Decimal(value="27"),
        )

        with_income = build_report_data(
            sales=[], statement=make_statement(other_income=(promotion,)), year=2026
        )
        without = build_report_data(
            sales=[make_sale(year=2026, gain_loss="10")],
            statement=make_statement(),
            year=2026,
        )

        assert [n.category for n in other_income_notices(data=with_income)] == [
            OTHER_INCOME_CATEGORY
        ]
        assert other_income_notices(data=without) == []

    def test_notices_are_grouped_by_category_in_order_of_appearance(self) -> None:
        """
        Each category is printed once, with its own notes under it.

        Returns:
            None.
        """

        console, buf = make_console()

        print_notices(
            console=console,
            notices=[
                Notice(message="primero", category="Extracto"),
                Notice(message="segundo", category="Regla"),
                Notice(message="tercero", category="Extracto"),
            ],
        )
        out = buf.getvalue()

        assert out.count("Extracto") == 1
        assert out.count("Regla") == 1
        assert out.index("Extracto") < out.index("primero") < out.index("tercero")
        assert out.index("tercero") < out.index("Regla") < out.index("segundo")

    def test_a_severe_notice_is_red_and_the_rest_yellow(self) -> None:
        """
        An error is told apart from a warning by its color.

        Returns:
            None.
        """

        buffer = io.StringIO()
        console = Console(file=buffer, force_terminal=True, color_system="standard")

        print_notices(
            console=console,
            notices=[
                Notice(message="grave", category="Extracto", severe=True),
                Notice(message="leve", category="Extracto"),
            ],
        )
        out = buffer.getvalue()

        assert "\x1b[31mgrave" in out
        assert "\x1b[33mleve" in out

    def test_notices_sit_between_the_title_and_the_first_section(self) -> None:
        """
        The report opens with its title, then the notes, then the
        sections.

        Returns:
            None.
        """

        console, buf = make_console()
        report = build_report_data(
            sales=[make_sale(year=2026, gain_loss="10")],
            statement=make_statement(),
            year=2026,
        )

        print_report(
            data=report,
            console=console,
            notices=[Notice(message="aviso único", category="Extracto")],
        )
        out = buf.getvalue()

        assert out.index("INFORME FISCAL") < out.index("aviso único")
        assert out.index("aviso único") < out.index("Ventas del ejercicio")

    def test_the_collector_turns_warnings_into_notices(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """
        Warnings and errors of the package travel with the report.

        They are kept off the log meanwhile, and what is below a warning
        is passed on untouched.

        Args:
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        log = logging.getLogger(name=f"{PACKAGE_LOGGER}.parsing")

        with caplog.at_level(level=logging.INFO), collect_notices() as notices:
            log.info("solo informativo")
            log.warning("un aviso")
            log.error("un error")

        assert [(item.message, item.severe) for item in notices] == [
            ("un aviso", False),
            ("un error", True),
        ]
        assert all(item.category == "Extracto" for item in notices)
        assert "solo informativo" in caplog.text
        assert "un aviso" not in caplog.text

    def test_the_collector_leaves_the_logger_as_it_found_it(self) -> None:
        """
        The handler is removed and propagation is restored, whatever it
        was.

        Returns:
            None.
        """

        package = logging.getLogger(name=PACKAGE_LOGGER)

        for propagate in (True, False):
            package.propagate = propagate
            handlers = list(package.handlers)

            with collect_notices():
                pass

            assert package.propagate is propagate
            assert package.handlers == handlers

        package.propagate = True

    def test_a_failed_run_still_logs_its_warnings(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """
        If the run fails midway the warnings reach the log, not the
        void.

        Args:
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        log = logging.getLogger(name=f"{PACKAGE_LOGGER}.parsing")

        with (
            caplog.at_level(level=logging.WARNING),
            pytest.raises(expected_exception=RuntimeError),
        ):
            with collect_notices() as notices:
                log.warning("aviso antes del fallo")
                raise RuntimeError("fallo")

        assert notices == []
        assert "aviso antes del fallo" in caplog.text
        assert logging.getLogger(name=PACKAGE_LOGGER).propagate is True

    def test_the_summary_adds_up_from_the_base_to_the_net_return(self) -> None:
        """
        Base, quota, amount to pay and net return follow from one
        another.

        A gain of 1000 and a dividend of 100 with 19 withheld make a
        base of 1100 and a quota of 209, so 190 is left to pay. The net
        return takes the quota and the costs off the realized 1100.

        Returns:
            None.
        """

        statement = make_statement(
            dividends=[make_dividend(year=2026, gross="100", withholding="19")],
            connectivity_fees=Decimal(value="5"),
            interest_expense=Decimal(value="3"),
        )
        report = build_report_data(
            sales=[make_sale(year=2026, gain_loss="1000")],
            statement=statement,
            year=2026,
        )
        out = render_report(data=report)
        rows = table_rows(out=out)

        assert rows["BASE DEL AHORRO"] == "1100.00"
        assert rows["CUOTA ESTIMADA"] == "209.00"
        assert rows["Retenciones españolas (pago a cuenta)"] == "-19.00"
        assert rows["A INGRESAR"] == "190.00"
        assert rows["Resultado antes de impuestos y gastos"] == "1100.00"
        assert rows["Cuota estimada tras deducciones"] == "-209.00"
        assert rows["Comisiones de conectividad"] == "-5.00"
        assert rows["Intereses deudores"] == "-3.00"
        assert rows["RENTABILIDAD NETA REAL"] == "883.00"

    @pytest.mark.parametrize(
        argnames=("part", "whole", "expected"),
        argvalues=[
            ("10", "30", "33.33"),
            ("-5", "60", "-8.33"),
            ("2000", "30000", "6.67"),
            ("1", "800", "0.13"),
            ("10", "0", None),
        ],
    )
    def test_percentage_of_rounds_half_up_and_guards_zero(
        self, part: str, whole: str, expected: str | None
    ) -> None:
        """
        A percentage has two decimals and nothing to measure against is
        ``None``.

        Args:
            part: Amount to express, in decimal notation.
            whole: Amount it is measured against, in decimal notation.
            expected: Expected percentage, or ``None`` for a zero whole.

        Returns:
            None.
        """

        result = percentage_of(part=Decimal(value=part), whole=Decimal(value=whole))

        assert result == (Decimal(value=expected) if expected is not None else None)
