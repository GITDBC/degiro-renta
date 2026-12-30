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
from degiro_renta.calculation.declaration import build_return_entries, classify_block
from degiro_renta.domain.operations import Operation, OperationType
from degiro_renta.domain.tax_return import ReturnBlock
from tests.conftest import (
    make_buy,
    make_operation,
    make_sell,
    render_report,
    report_for,
)

SHARE: Final[str] = "ES0000000031"
SHARE_NAME: Final[str] = "Foo SA"
FUND: Final[str] = "IE0000000031"
FUND_NAME: Final[str] = "iShares Core Qux World UCITS ETF USD (Acc)"
SOCIMI: Final[str] = "ES0000000041"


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
            operations=[
                buy(
                    day=date(year=2026, month=1, day=12),
                    isin=SHARE,
                    quantity=20,
                    amount="-900",
                ),
                buy(
                    day=date(year=2026, month=2, day=3),
                    isin=SHARE,
                    quantity=20,
                    amount="-850",
                ),
                sell(
                    day=date(year=2026, month=4, day=20),
                    isin=SHARE,
                    quantity=20,
                    amount="1048",
                ),
                sell(
                    day=date(year=2026, month=9, day=8),
                    isin=SHARE,
                    quantity=20,
                    amount="780",
                ),
            ]
        )

        entries = build_return_entries(
            sales=report.sales, deferrals=report.wash_sale.deferrals
        )

        assert len(entries) == 1
        assert len(entries[0].sales) == 2
        assert entries[0].transfer_value == Decimal(value="1824.00")
        assert entries[0].acquisition_cost == Decimal(value="1754.00")
        assert entries[0].result == Decimal(value="70.00")
        assert entries[0].computable_loss == Decimal(value=0)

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
            operations=[
                buy(
                    day=date(year=2026, month=1, day=12),
                    isin=SHARE,
                    quantity=2,
                    amount="-133.33",
                    fee="0",
                ),
                sell(
                    day=date(year=2026, month=3, day=2),
                    isin=SHARE,
                    quantity=1,
                    amount="75",
                    fee="0",
                ),
                buy(
                    day=date(year=2026, month=1, day=13),
                    isin=FUND,
                    quantity=7,
                    amount="-250",
                    fee="-1",
                ),
                sell(
                    day=date(year=2026, month=5, day=4),
                    isin=FUND,
                    quantity=7,
                    amount="261.37",
                    fee="-1",
                ),
            ]
        )

        entries = build_return_entries(
            sales=report.sales, deferrals=report.wash_sale.deferrals
        )

        assert sum(entry.result for entry in entries) == report.sales_gain_loss
        assert report.sales[0].acquisition_cost == Decimal(value="66.67")
        assert report.sales[0].gain_loss == Decimal(value="8.33")

    def test_an_etf_goes_to_the_block_of_listed_funds(self) -> None:
        """
        A UCITS ETF is declared with the listed funds and a listed share
        with the shares, and the shares come first.

        Returns:
            None.
        """

        report = report_for(
            operations=[
                buy(
                    day=date(year=2026, month=1, day=13),
                    isin=FUND,
                    quantity=10,
                    amount="-1000",
                ),
                buy(
                    day=date(year=2026, month=1, day=14),
                    isin=SHARE,
                    quantity=10,
                    amount="-500",
                ),
                sell(
                    day=date(year=2026, month=6, day=1),
                    isin=FUND,
                    quantity=10,
                    amount="1100",
                ),
                sell(
                    day=date(year=2026, month=6, day=2),
                    isin=SHARE,
                    quantity=10,
                    amount="550",
                ),
            ]
        )

        entries = build_return_entries(
            sales=report.sales, deferrals=report.wash_sale.deferrals
        )

        assert [(entry.block, entry.isin) for entry in entries] == [
            (ReturnBlock.SHARES, SHARE),
            (ReturnBlock.LISTED_FUNDS, FUND),
        ]
        assert classify_block(
            product="Xtrackers II EUR Overnight Rate Swap UCITS 1C"
        ) is (ReturnBlock.LISTED_FUNDS)
        assert (
            classify_block(product="Industria de Diseno Textil SA")
            is ReturnBlock.SHARES
        )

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
            operations=[
                buy(
                    day=date(year=2026, month=1, day=12),
                    isin=SHARE,
                    quantity=30,
                    amount="-1498",
                ),
                sell(
                    day=date(year=2026, month=2, day=2),
                    isin=SHARE,
                    quantity=10,
                    amount="600",
                ),
                sell(
                    day=date(year=2026, month=6, day=1),
                    isin=SHARE,
                    quantity=10,
                    amount="402",
                ),
                buy(
                    day=date(year=2026, month=6, day=8),
                    isin=SHARE,
                    quantity=10,
                    amount="-410",
                ),
            ]
        )

        entries = build_return_entries(
            sales=report.sales, deferrals=report.wash_sale.deferrals
        )

        assert [(entry.repurchased, entry.result) for entry in entries] == [
            (False, Decimal(value="98.00")),
            (True, Decimal(value="-100.00")),
        ]
        assert entries[1].computable_loss == Decimal(value=0)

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
            operations=[
                buy(
                    day=date(year=2026, month=1, day=13),
                    isin=FUND,
                    quantity=10,
                    amount="-1000",
                ),
                buy(
                    day=date(year=2026, month=1, day=14),
                    isin=SHARE,
                    quantity=10,
                    amount="-500",
                ),
                sell(
                    day=date(year=2026, month=6, day=1),
                    isin=FUND,
                    quantity=10,
                    amount="950",
                ),
                sell(
                    day=date(year=2026, month=6, day=2),
                    isin=SHARE,
                    quantity=10,
                    amount="550",
                ),
            ]
        )
        out = render_report(data=report)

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
            operations=[
                buy(
                    day=date(year=2026, month=1, day=14),
                    isin=SHARE,
                    quantity=5,
                    amount="-249",
                ),
                buy(
                    day=date(year=2026, month=2, day=16),
                    isin=SHARE,
                    quantity=5,
                    amount="-249",
                ),
                sell(
                    day=date(year=2026, month=6, day=2),
                    isin=SHARE,
                    quantity=5,
                    amount="276",
                ),
                sell(
                    day=date(year=2026, month=7, day=2),
                    isin=SHARE,
                    quantity=5,
                    amount="276",
                ),
            ]
        )
        out = render_report(data=report)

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
            operations=[
                make_operation(
                    day=date(year=2026, month=1, day=14),
                    operation_type=OperationType.BUY,
                    quantity=10,
                    amount="-200",
                    isin=SOCIMI,
                    fee="-2",
                    product=name,
                ),
                make_operation(
                    day=date(year=2026, month=6, day=2),
                    operation_type=OperationType.SELL,
                    quantity=10,
                    amount="230",
                    isin=SOCIMI,
                    fee="-2",
                    product=name,
                ),
            ]
        )
        out = render_report(data=report)
        lines = out.splitlines()

        assert classify_block(product=name) is ReturnBlock.SOCIMI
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

    return make_buy(
        day=day, quantity=quantity, amount=amount, isin=isin, fee=fee, product=name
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

    return make_sell(
        day=day, quantity=quantity, amount=amount, isin=isin, fee=fee, product=name
    )
