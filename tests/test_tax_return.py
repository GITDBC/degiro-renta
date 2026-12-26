"""
Tests of the entries of the sales in the section F2 of the return: one
entry per issuer with the global amounts of the exercise, the block of
shares, of listed funds or of SOCIMI, the deferred losses and the boxes
printed in the report.

Attributes:
    SHARE: ISIN of a Spanish listed share.
    SHARE_NAME: Name of that share, as the statement writes it.
    FUND: ISIN of an Irish UCITS ETF.
    FUND_NAME: Name of that ETF, as the statement writes it.
    SOCIMI: ISIN of a Spanish SOCIMI.
"""

# Standard libraries
from datetime import date
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta import build_report_data, calculate_fifo, print_report
from degiro_renta.calculation.declaration import (
    ReturnBlock,
    build_return_entries,
    classify_block,
)
from degiro_renta.domain.operations import Operation, OperationType
from degiro_renta.domain.report import ReportData
from tests.conftest import make_console, make_operation, make_statement

SHARE: Final[str] = "ES0000000031"
SHARE_NAME: Final[str] = "Foo SA"
FUND: Final[str] = "IE0000000031"
FUND_NAME: Final[str] = "iShares Core Qux World UCITS ETF USD (Acc)"
SOCIMI: Final[str] = "ES0000000041"


def buy(day: date, isin: str, quantity: int, amount: str, fee: str = "-2") -> Operation:
    """
    Build a purchase in EUR with the broker's cost of the order.

    Args:
        day: Date of the purchase.
        isin: ISIN identifier of the instrument.
        quantity: Units bought.
        amount: Consideration in EUR, negative, in decimal notation.
        fee: Cost of the order in EUR, negative, in decimal notation.

    Returns:
        The purchase, named after the share or the ETF of the tests.
    """

    name = FUND_NAME if isin == FUND else SHARE_NAME

    return make_operation(
        day, OperationType.BUY, quantity, amount, isin=isin, fee=fee, product=name
    )


def sell(
    day: date, isin: str, quantity: int, amount: str, fee: str = "-2"
) -> Operation:
    """
    Build a sale in EUR with the broker's cost of the order.

    Args:
        day: Date of the sale.
        isin: ISIN identifier of the instrument.
        quantity: Units sold.
        amount: Consideration in EUR, positive, in decimal notation.
        fee: Cost of the order in EUR, negative, in decimal notation.

    Returns:
        The sale, named after the share or the ETF of the tests.
    """

    name = FUND_NAME if isin == FUND else SHARE_NAME

    return make_operation(
        day, OperationType.SELL, quantity, amount, isin=isin, fee=fee, product=name
    )


def report_for(operations: list[Operation]) -> ReportData:
    """
    Build the 2026 report of some operations over a statement that
    covers the whole exercise.

    Args:
        operations: Normalized operations of the statement, oldest
            first.

    Returns:
        The report data of the 2026 exercise.
    """

    sales, _ = calculate_fifo(operations)
    statement = make_statement(operations=operations)

    return build_report_data(sales, statement, year=2026)


class TestTaxReturn:
    """
    Tests of how the sales of the exercise become the entries of the
    return and of the boxes the report prints for them.
    """

    def test_the_sales_of_one_issuer_add_up_into_one_entry(self) -> None:
        """
        Two sales of the same share in the year, one with a gain and one
        with a loss, are one entry with the global amounts: 1046 + 778
        EUR transmitted against 902 + 852 EUR of cost, a 70 EUR gain.

        Returns:
            None.
        """

        report = report_for(
            [
                buy(date(2026, 1, 12), SHARE, 20, "-900"),
                buy(date(2026, 2, 3), SHARE, 20, "-850"),
                sell(date(2026, 4, 20), SHARE, 20, "1048"),
                sell(date(2026, 9, 8), SHARE, 20, "780"),
            ]
        )

        entries = build_return_entries(report.sales, report.wash_sale.deferrals)

        assert len(entries) == 1
        assert len(entries[0].sales) == 2
        assert entries[0].transfer_value == Decimal("1824.00")
        assert entries[0].acquisition_cost == Decimal("1754.00")
        assert entries[0].result == Decimal("70.00")
        assert entries[0].computable_loss == Decimal(0)

    def test_the_entries_add_up_to_the_gains_of_the_sales(self) -> None:
        """
        Two units bought for 133.33 EUR cost 66.665 EUR each. Selling
        one for 75 EUR declares a cost of 66.67 EUR, so the return
        computes a gain of 8.33 EUR, not the 8.34 EUR that rounding the
        exact gain would give. The entries then add up to the gains of
        the report, and the base the report estimates is the one the
        return computes.

        Returns:
            None.
        """

        report = report_for(
            [
                buy(date(2026, 1, 12), SHARE, 2, "-133.33", fee="0"),
                sell(date(2026, 3, 2), SHARE, 1, "75", fee="0"),
                buy(date(2026, 1, 13), FUND, 7, "-250", fee="-1"),
                sell(date(2026, 5, 4), FUND, 7, "261.37", fee="-1"),
            ]
        )

        entries = build_return_entries(report.sales, report.wash_sale.deferrals)

        assert sum(entry.result for entry in entries) == report.sales_gain_loss
        assert report.sales[0].acquisition_cost == Decimal("66.67")
        assert report.sales[0].gain_loss == Decimal("8.33")

    def test_an_etf_goes_to_the_block_of_listed_funds(self) -> None:
        """
        A UCITS ETF is declared with the listed funds and a listed share
        with the shares, and the shares come first.

        Returns:
            None.
        """

        report = report_for(
            [
                buy(date(2026, 1, 13), FUND, 10, "-1000"),
                buy(date(2026, 1, 14), SHARE, 10, "-500"),
                sell(date(2026, 6, 1), FUND, 10, "1100"),
                sell(date(2026, 6, 2), SHARE, 10, "550"),
            ]
        )

        entries = build_return_entries(report.sales, report.wash_sale.deferrals)

        assert [(entry.block, entry.isin) for entry in entries] == [
            (ReturnBlock.SHARES, SHARE),
            (ReturnBlock.LISTED_FUNDS, FUND),
        ]
        assert classify_block("Xtrackers II EUR Overnight Rate Swap UCITS 1C") is (
            ReturnBlock.LISTED_FUNDS
        )
        assert classify_block("Industria de Diseno Textil SA") is ReturnBlock.SHARES

    def test_a_deferred_loss_has_its_own_entry_with_nothing_computable(
        self,
    ) -> None:
        """
        Sell 10 units at a 100 EUR loss and buy them back a week later.
        The whole loss is deferred, so it goes into an entry of its own
        with the repurchase marked and nothing computable this year. An
        earlier sale of the same share with a gain keeps its own entry.

        Returns:
            None.
        """

        report = report_for(
            [
                buy(date(2026, 1, 12), SHARE, 30, "-1498"),
                sell(date(2026, 2, 2), SHARE, 10, "600"),
                sell(date(2026, 6, 1), SHARE, 10, "402"),
                buy(date(2026, 6, 8), SHARE, 10, "-410"),
            ]
        )

        entries = build_return_entries(report.sales, report.wash_sale.deferrals)

        assert [(entry.repurchased, entry.result) for entry in entries] == [
            (False, Decimal("98.00")),
            (True, Decimal("-100.00")),
        ]
        assert entries[1].computable_loss == Decimal(0)

    def test_the_report_prints_the_boxes_of_each_block(self) -> None:
        """
        The report gives each block a section of its own, named after
        what it holds, and, for each entry, the box, its label and the
        value to type: transmissions, acquisitions and result, then the
        totals of the block. It names the model the numbers come from.

        Returns:
            None.
        """

        report = report_for(
            [
                buy(date(2026, 1, 13), FUND, 10, "-1000"),
                buy(date(2026, 1, 14), SHARE, 10, "-500"),
                sell(date(2026, 6, 1), FUND, 10, "950"),
                sell(date(2026, 6, 2), SHARE, 10, "550"),
            ]
        )
        console, buf = make_console()

        print_report(report, console=console)
        out = buf.getvalue()

        assert "Ventas del ejercicio · Acciones" in out
        assert "Ventas del ejercicio · ETF" in out
        assert "del modelo 100 de 2025" in out
        for box, value in [
            ("0327", SHARE_NAME),
            ("0328", "548.00"),
            ("0331", "502.00"),
            ("0332", "46.00"),
            ("0339", "46.00"),
            ("0340", "0.00"),
            ("2227", "948.00"),
            ("2229", "1002.00"),
            ("2233", "-54.00"),
            ("2234", "-54.00"),
            ("2235", "0.00"),
            ("2236", "-54.00"),
        ]:
            line = next(line for line in out.splitlines() if f"│ {box} " in line)
            assert value in line, (box, line)

    def test_each_entry_shows_its_return_without_the_fifo_detail(self) -> None:
        """
        Two sales of a share bought for 502 EUR in two lots return 548
        EUR, a 46 EUR gain, which is 9.16 % of the cost. The entry shows
        that percentage as information the return does not ask for, and
        the report does not list the lots of each sale.

        Returns:
            None.
        """

        report = report_for(
            [
                buy(date(2026, 1, 14), SHARE, 5, "-249"),
                buy(date(2026, 2, 16), SHARE, 5, "-249"),
                sell(date(2026, 6, 2), SHARE, 5, "276"),
                sell(date(2026, 7, 2), SHARE, 5, "276"),
            ]
        )
        console, buf = make_console()

        print_report(report, console=console)
        out = buf.getvalue()

        assert "548.00" in next(line for line in out.splitlines() if "│ 0328 " in line)
        assert "9.16 %" in next(
            line for line in out.splitlines() if "Rentabilidad" in line
        )
        assert "14-01-2026" not in out
        assert "Valor transm." not in out

    def test_a_socimi_goes_to_the_block_of_collective_investment(self) -> None:
        """
        The model 100 declares the sale of shares of a SOCIMI in the
        block 0310 to 0325, with the tax ID of the company and without
        its name. Buying 10 shares for 202 EUR and selling them for 228
        EUR gives a 26 EUR gain in box 0316.

        Returns:
            None.
        """

        name = "Bar Properties SOCIMI, S.A."
        report = report_for(
            [
                make_operation(
                    date(2026, 1, 14),
                    OperationType.BUY,
                    10,
                    "-200",
                    isin=SOCIMI,
                    fee="-2",
                    product=name,
                ),
                make_operation(
                    date(2026, 6, 2),
                    OperationType.SELL,
                    10,
                    "230",
                    isin=SOCIMI,
                    fee="-2",
                    product=name,
                ),
            ]
        )
        console, buf = make_console()

        print_report(report, console=console)
        lines = buf.getvalue().splitlines()

        assert classify_block(name) is ReturnBlock.SOCIMI
        assert any("Ventas del ejercicio · SOCIMI" in line for line in lines)
        assert any("casillas 0310 a 0325" in line for line in lines)
        for box, value in [
            ("0311", "No figura en el extracto"),
            ("0312", "228.00"),
            ("0315", "202.00"),
            ("0316", "26.00"),
            ("0324", "26.00"),
            ("0325", "0.00"),
        ]:
            line = next(line for line in lines if f"│ {box} " in line)
            assert value in line, (box, line)
        assert not any("│ 0327 " in line for line in lines)
