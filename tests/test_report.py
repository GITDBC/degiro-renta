"""
Tests of the tax report rendered to the console, from the sales and
the declaration lines to the quota and the net return.
"""

# Standard libraries
from dataclasses import replace
from datetime import date
from decimal import Decimal

# 3pps
import pytest

# Own modules
from degiro_renta import build_report_data
from degiro_renta.domain.income import DividendIncome, OtherIncome
from degiro_renta.domain.operations import (
    AcquisitionMatch,
    Operation,
    OperationType,
    Sale,
    UnvaluedOperation,
)
from tests.conftest import (
    make_buy,
    make_operation,
    make_sale,
    make_statement,
    render_report,
    table_rows,
)


class TestReport:
    """
    Tests of the sections and figures the tax report prints.
    """

    def test_print_report_includes_sections_with_tax(
        self,
        simple_sales: list[Sale],
    ) -> None:
        """
        Verify that with tax all the key sections are printed.

        Args:
            simple_sales: Synthetic sale with a positive gain/loss of 50
                EUR.

        Returns:
            None.
        """

        out = render(sales=simple_sales, connectivity_fees=Decimal(value="5.00"))

        assert "Ventas del ejercicio" in out
        assert "Resumen fiscal" in out
        assert "Ganancias y pérdidas patrimoniales del ejercicio" in out
        assert "50.00" in out
        assert "CUOTA ESTIMADA" in out
        assert "9.50" in out
        assert "RENTABILIDAD NETA REAL" in out
        assert "IE0000000099" in out

    def test_a_loss_line_with_a_repurchase_raises_the_two_month_block(
        self,
        simple_sales: list[Sale],
    ) -> None:
        """
        A line in loss with a repurchase still held is deferred and
        shown.

        The ten units sold are all transmitted, and five are bought back
        on 10 March and kept. Art. 33.5.f LIRPF defers the loss of five
        units in loss, the -5.00 EUR of the first line.

        Args:
            simple_sales: Synthetic sale with a positive gain/loss of 50
                EUR.

        Returns:
            None.
        """

        sale = simple_sales[0]
        detailed = [
            replace(
                sale,
                matches=(
                    AcquisitionMatch(
                        acquisition_date=date(year=2026, month=1, day=15),
                        quantity=5,
                        acquisition_cost=Decimal(value="80.00"),
                        transfer_value=Decimal(value="75.00"),
                    ),
                    AcquisitionMatch(
                        acquisition_date=date(year=2026, month=2, day=20),
                        quantity=5,
                        acquisition_cost=Decimal(value="20.00"),
                        transfer_value=Decimal(value="75.00"),
                    ),
                ),
            )
        ]
        operations = [
            make_buy(
                day=date(year=2026, month=1, day=15),
                quantity=5,
                amount="-80.00",
                isin="IE0000000099",
                fee="0.00",
            ),
            make_operation(
                day=date(year=2026, month=2, day=20),
                operation_type=OperationType.BUY,
                quantity=5,
                amount="-20.00",
                isin="IE0000000099",
                fee="0.00",
            ),
            make_operation(
                day=date(year=2026, month=3, day=1),
                operation_type=OperationType.SELL,
                quantity=10,
                amount="150.00",
                isin="IE0000000099",
                fee="0.00",
            ),
            make_operation(
                day=date(year=2026, month=3, day=10),
                operation_type=OperationType.BUY,
                quantity=5,
                amount="-14.00",
                isin="IE0000000099",
                fee="0.00",
            ),
        ]

        out = render(sales=detailed, operations=operations)

        assert "Regla de los dos meses" in out
        assert "10-03-2026" in out
        assert "-5.00" in out

    def test_a_loss_line_without_repurchases_is_left_alone(
        self,
        simple_sales: list[Sale],
    ) -> None:
        """
        No two-month block appears when nothing was bought in the
        window.

        The acquisition the loss comes from is the element transmitted,
        not a repurchase of it, so on its own it raises nothing.

        Args:
            simple_sales: Synthetic sale with a positive gain/loss of 50
                EUR.

        Returns:
            None.
        """

        sale = simple_sales[0]
        detailed = [
            replace(
                sale,
                matches=(
                    AcquisitionMatch(
                        acquisition_date=date(year=2026, month=1, day=15),
                        quantity=10,
                        acquisition_cost=Decimal(value="160.00"),
                        transfer_value=Decimal(value="150.00"),
                    ),
                ),
            )
        ]
        operations = [
            make_buy(
                day=date(year=2026, month=1, day=15),
                quantity=10,
                amount="-160.00",
                isin="IE0000000099",
                fee="0.00",
            )
        ]

        out = render(sales=detailed, operations=operations)

        assert "regla de los dos meses" not in out.lower()

    def test_a_foreign_withholding_is_not_subtracted_from_the_quota(
        self,
        simple_sales: list[Sale],
    ) -> None:
        """
        The report sends a foreign withholding to the deduction, not the
        quota, nor to the box of the Spanish withholdings (0597), while
        the gross dividend still goes to box 0029.

        Treating it as a payment on account would refund a tax Spain
        never collected.

        Args:
            simple_sales: Synthetic sale with a positive gain/loss of 50
                EUR.

        Returns:
            None.
        """

        dividends = [
            DividendIncome(
                date=date(year=2026, month=6, day=18),
                isin="US0000000011",
                product="BAZ INC",
                gross_eur=Decimal(value="100.00"),
                withholding_eur=Decimal(value="15.00"),
                domestic=False,
            )
        ]

        out = render(sales=simple_sales, dividends=dividends)

        assert "Retención extranjera" in out
        assert "doble imposición" in out
        assert "Retenciones españolas (pago a cuenta)" not in out
        assert "casilla 0029" in out
        assert "casilla 0597" in out
        assert dividend_totals(out=out) == ["100.00", "0.00", "15.00", "85.00"]

    def test_interest_reaches_the_base_and_its_own_block(self) -> None:
        """
        Credit interest is shown with its box of the return (0027) and
        integrated into the savings base.

        Returns:
            None.
        """

        out = render_report(
            data=build_report_data(
                sales=[],
                statement=make_statement(interest_income=Decimal(value="12.34")),
            )
        )

        assert "Intereses de la cuenta" in out
        assert "12.34" in box_line(out=out, box="0027")
        assert table_rows(out=out)["BASE DEL AHORRO"] == "12.34"

    def test_debit_interest_only_reduces_the_net_return(self) -> None:
        """
        Interest charged on the balance reduces the real return only.

        It is neither a FIFO cost nor a deductible expense of the
        returns.

        Returns:
            None.
        """

        out = render_report(
            data=build_report_data(
                sales=[],
                statement=make_statement(interest_expense=Decimal(value="3.00")),
            )
        )

        assert "Intereses deudores" in out
        assert "-3.00" in out
        assert "RENTABILIDAD NETA REAL" in out

    def test_excluded_trades_are_named(self) -> None:
        """
        A trade with no euro value is listed, not quietly missing.

        Returns:
            None.
        """

        unvalued = (
            UnvaluedOperation(
                date=date(year=2026, month=1, day=15),
                isin="US0000000099",
                description="Compra 10 Fake@10 USD (US0000000099)",
                amount=Decimal(value="-100.00"),
                currency="USD",
            ),
        )
        out = render_report(
            data=build_report_data(
                sales=[],
                statement=make_statement(unvalued_operations=unvalued),
            )
        )

        assert "Operaciones excluidas por no tener contravalor en EUR" in out
        assert "US0000000099" in out

    def test_promotions_are_shown_outside_the_base(self) -> None:
        """
        A promotion is reported without being integrated into any base.

        Returns:
            None.
        """

        other = (
            OtherIncome(
                date=date(year=2026, month=4, day=3),
                description="Promoción DEGIRO reembolso",
                amount_eur=Decimal(value="27.00"),
            ),
        )
        out = render_report(
            data=build_report_data(
                sales=[],
                statement=make_statement(other_income=other),
            )
        )

        assert "Otros importes abonados" in out
        assert "27.00" in out
        # Nothing to tax, the amount stays out of the savings base.
        assert table_rows(out=out)["BASE DEL AHORRO"] == "0.00"
        assert "A INGRESAR" not in out

    def test_print_report_without_sales(self) -> None:
        """
        Verify that without sales it prints total 0 and no net return.

        Returns:
            None.
        """

        out = render(sales=[])

        assert "Ganancias y pérdidas patrimoniales del ejercicio" in out
        assert "0.00" in out
        assert "Sin ventas en el ejercicio." in out
        assert "RENTABILIDAD NETA" not in out
        assert "A INGRESAR" not in out

    def test_net_return_lists_only_the_costs_there_are(
        self,
        simple_sales: list[Sale],
    ) -> None:
        """
        Without connectivity fees or debit interest no cost row appears.

        Args:
            simple_sales: Synthetic sale with a positive gain/loss of 50
                EUR.

        Returns:
            None.
        """

        out = render(sales=simple_sales)

        assert "RENTABILIDAD NETA REAL" in out
        assert "Comisiones de conectividad" not in out
        assert "Intereses deudores" not in out

    def test_print_report_loss_shows_the_realized_loss_without_quota(
        self,
        losing_sales: list[Sale],
    ) -> None:
        """
        A net loss has no quota to pay, yet the return is still
        reported.

        The return is the realized result, so the loss must be visible,
        and the quota block says there is nothing to tax.

        Args:
            losing_sales: Synthetic sale closing at a 50 EUR loss.

        Returns:
            None.
        """

        out = render(sales=losing_sales)

        assert "-50.00" in out
        assert "RENTABILIDAD NETA" in out
        assert "A INGRESAR" not in out

    def test_print_report_without_dividends_states_it(self) -> None:
        """
        The dividend section is always rendered, empty when there are
        none.

        Keeping the section visible tells the user the concept was
        considered rather than silently skipped.

        Returns:
            None.
        """

        out = render(sales=[])

        assert "Dividendos cobrados" in out
        assert "Sin dividendos en el ejercicio." in out

    def test_print_report_shows_dividends_and_withholdings(
        self,
        simple_sales: list[Sale],
    ) -> None:
        """
        Dividends, their withholding and the resulting net are rendered,
        with the boxes of the return: the gross amount in 0029 and the
        Spanish withholding in 0597.

        The withholding is a payment on account, so it must be visible
        apart from the gross amount and subtracted from the quota.

        Args:
            simple_sales: Synthetic sale with a positive gain/loss of 50
                EUR.

        Returns:
            None.
        """

        dividends = [
            DividendIncome(
                date=date(year=2026, month=7, day=10),
                isin="ES0000000021",
                product="FOO SA",
                gross_eur=Decimal(value="12.00"),
                withholding_eur=Decimal(value="2.28"),
            )
        ]

        out = render(sales=simple_sales, dividends=dividends)

        assert "Dividendos cobrados" in out
        assert "FOO SA" in out
        assert "casilla 0029" in out
        assert "casilla 0597" in out
        assert "Retención extranjera" not in out
        assert dividend_totals(out=out) == ["12.00", "2.28", "9.72"]
        assert "Casillas del modelo 100 de 2025" in out

        # Savings base = 50.00 gains + 12.00 dividends;
        # quota = 19% = 11.78.
        assert "BASE DEL AHORRO" in out
        assert "62.00" in out
        assert "11.78" in out
        assert "Retenciones españolas (pago a cuenta)" in out
        assert "A INGRESAR" in out

    def test_withholdings_above_the_quota_yield_a_refund(self) -> None:
        """
        An excess withholding is reported as an amount to be refunded.

        The quota is 19% of the 100 EUR dividend, the rate of the first
        bracket, so 11 of the 30 EUR withheld must come back.

        Returns:
            None.
        """

        dividends = [
            DividendIncome(
                date=date(year=2026, month=7, day=10),
                isin="ES0000000021",
                product="FOO SA",
                gross_eur=Decimal(value="100.00"),
                withholding_eur=Decimal(value="30.00"),
            )
        ]

        out = render(sales=[], dividends=dividends)

        assert "A DEVOLVER" in out
        assert "11.00" in out

    def test_losses_offset_dividends_up_to_the_legal_limit(
        self,
        losing_sales: list[Sale],
    ) -> None:
        """
        A negative gains balance only offsets 25% of the dividend
        balance.

        The rest is not lost. It is reported as carried forward to the
        next four years (art. 49 LIRPF).

        Args:
            losing_sales: Synthetic sale closing at a 50 EUR loss.

        Returns:
            None.
        """

        dividends = [
            DividendIncome(
                date=date(year=2026, month=7, day=10),
                isin="ES0000000021",
                product="FOO SA",
                gross_eur=Decimal(value="100.00"),
                withholding_eur=Decimal(value="19.00"),
            )
        ]

        out = render(sales=losing_sales, dividends=dividends)

        # Losses of 50.00 may only offset 25.00 (25% of 100.00
        # dividends).
        assert "Compensación de pérdidas" in out
        assert "-25.00" in out
        assert "Saldos negativos pendientes de compensar" in out


@pytest.fixture
def simple_sales() -> list[Sale]:
    """
    Return a synthetic sale with a positive gain/loss of 50 EUR.

    Returns:
        A single sale of ten units of ``IE0000000099`` on 1 March 2026.
    """

    return [
        make_sale(
            year=2026,
            gain_loss="50.00",
            month=3,
            day=1,
            isin="IE0000000099",
            product="TEST",
            quantity=10,
        )
    ]


@pytest.fixture
def losing_sales() -> list[Sale]:
    """
    Return a synthetic sale closing at a 50 EUR loss.

    Returns:
        A single sale of ten units of ``IE0000000099`` on 1 March 2026,
        bought for 200 EUR.
    """

    return [
        make_sale(
            year=2026,
            gain_loss="-50.00",
            month=3,
            day=1,
            isin="IE0000000099",
            product="TEST",
            quantity=10,
            acquisition_cost="200.00",
        )
    ]


def render(
    sales: list[Sale],
    *,
    connectivity_fees: Decimal = Decimal(value=0),
    dividends: list[DividendIncome] | None = None,
    operations: list[Operation] | None = None,
) -> str:
    """
    Build the report aggregates and render them to a string.

    Args:
        sales: Sales matched by FIFO.
        connectivity_fees: Absolute total of connectivity fees.
        dividends: Dividends collected during the period.
        operations: Normalized operations of the statement.

    Returns:
        The rendered report as plain text.
    """

    return render_report(
        data=build_report_data(
            sales=sales,
            statement=make_statement(
                operations=operations,
                dividends=dividends,
                connectivity_fees=connectivity_fees,
            ),
        )
    )


def box_line(out: str, box: str) -> str:
    """
    Find the line of the report that holds a box of the return.

    Args:
        out: Rendered report.
        box: Number of the box, as the model writes it.

    Returns:
        The table row of that box.
    """

    return next(line for line in out.splitlines() if f"│ {box} " in line)


def dividend_totals(out: str) -> list[str]:
    """
    Read the amounts of the total row of the dividends table, whose
    columns name the boxes of the return.

    Args:
        out: Rendered report.

    Returns:
        The amounts of the total row, from the gross amount to the net.
    """

    section = out.split(sep="Dividendos cobrados", maxsplit=1)[1]
    row = next(line for line in section.splitlines() if "TOTAL" in line)
    cells = [cell.strip() for cell in row.split(sep="│")[1:-1]]

    return cells[3:]
