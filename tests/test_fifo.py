"""
Tests of the FIFO matching of sales against purchase lots.

Attributes:
    EXPECTED_PENDING_QUANTITY: Units left in the second lot after the
        partial sale of 15 units.
"""

# Standard libraries
from datetime import date
from decimal import Decimal
from typing import Final

# 3pps
import pytest

# Own modules
from degiro_renta import calculate_fifo
from tests.conftest import make_buy, make_sell

EXPECTED_PENDING_QUANTITY: Final[int] = 5


class TestFifo:
    """
    Tests of FIFO lot consumption, per ISIN, with fees capitalized into
    the cost and rounding to cents only at the ``Sale`` boundary.
    """

    def test_fifo_partial_sale_two_lots(self) -> None:
        """
        Verify a sale consumes FIFO across two lots and leaves the rest
        pending.

        Returns:
            None.
        """

        # Buy 10 units, amount 100 EUR + fee 1 EUR -> unit_cost 10.10
        # Buy 10 units, amount 200 EUR + fee 1 EUR -> unit_cost 20.10
        # Sell 15 units, amount 450 EUR - fee 1 EUR ->
        # transfer_value 449.00
        # FIFO: 10*10.10 + 5*20.10 = 101.00 + 100.50 = 201.50 cost
        # gain_loss = 449.00 - 201.50 = 247.50
        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-100",
                isin="X",
                fee="-1",
            ),
            make_buy(
                day=date(year=2026, month=1, day=2),
                quantity=10,
                amount="-200",
                isin="X",
                fee="-1",
            ),
            make_sell(
                day=date(year=2026, month=1, day=3),
                quantity=15,
                amount="450",
                isin="X",
                fee="-1",
            ),
        ]

        sales, lots = calculate_fifo(operations=ops)

        assert len(sales) == 1
        sale = sales[0]
        assert sale.acquisition_cost == Decimal(value="201.50")
        assert sale.transfer_value == Decimal(value="449.00")
        assert sale.gain_loss == Decimal(value="247.50")
        pending = list(lots["X"])
        assert len(pending) == 1
        assert pending[0].quantity == EXPECTED_PENDING_QUANTITY
        assert pending[0].unit_cost == Decimal(value="20.1")

    def test_fifo_isolated_per_isin(self) -> None:
        """
        Verify sales of one ISIN do not consume lots of another ISIN.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1), quantity=5, amount="-50", isin="X"
            ),
            make_buy(
                day=date(year=2026, month=1, day=2), quantity=5, amount="-100", isin="Y"
            ),
            make_sell(
                day=date(year=2026, month=1, day=3), quantity=5, amount="75", isin="X"
            ),
        ]

        sales, lots = calculate_fifo(operations=ops)

        assert sales[0].gain_loss == Decimal(value="25.00")
        assert len(lots["Y"]) == 1
        assert not lots["X"]

    def test_fifo_not_enough_lots_raises_error(self) -> None:
        """
        Verify selling more units than bought raises ``ValueError``.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1), quantity=5, amount="-50", isin="X"
            ),
            make_sell(
                day=date(year=2026, month=1, day=2), quantity=10, amount="100", isin="X"
            ),
        ]

        with pytest.raises(
            expected_exception=ValueError, match="Faltan lotes de compra"
        ):
            calculate_fifo(operations=ops)

    def test_fifo_sale_empties_lot_exactly(self) -> None:
        """
        Verify a sale consuming the whole lot removes it from the queue.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-100",
                isin="X",
            ),
            make_sell(
                day=date(year=2026, month=1, day=2), quantity=10, amount="150", isin="X"
            ),
        ]

        sales, lots = calculate_fifo(operations=ops)

        assert len(sales) == 1
        assert sales[0].gain_loss == Decimal(value="50.00")
        assert len(lots["X"]) == 0

    def test_fifo_zero_quantity_raises_error(self) -> None:
        """
        Verify an operation with zero quantity raises ``ValueError``.

        Returns:
            None.
        """

        # A buy with quantity 0 divided by zero when computing the unit
        # cost, causing an opaque ZeroDivisionError.
        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=0,
                amount="-100",
                isin="X",
                fee="-1",
            )
        ]

        with pytest.raises(expected_exception=ValueError, match="cantidad cero"):
            calculate_fifo(operations=ops)

    def test_fifo_purchase_fee_adds_to_cost(self) -> None:
        """
        Verify the purchase fee is capitalized into the lot unit cost.

        Returns:
            None.
        """

        # Buy 10 for EUR 100 + fee 1 -> unit_cost (100 + 1) / 10 =
        # 10.10.
        sales, lots = calculate_fifo(
            operations=[
                make_buy(
                    day=date(year=2026, month=1, day=1),
                    quantity=10,
                    amount="-100",
                    isin="X",
                    fee="-1",
                )
            ]
        )

        assert sales == []
        assert lots["X"][0].unit_cost == Decimal(value="10.10")

    def test_fifo_sale_fee_subtracts_from_transfer_value(self) -> None:
        """
        Verify the sale fee is deducted from the transfer value.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-100",
                isin="X",
            ),
            make_sell(
                day=date(year=2026, month=1, day=2),
                quantity=10,
                amount="150",
                isin="X",
                fee="-2",
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)

        assert sales[0].transfer_value == Decimal(value="148.00")

    def test_fifo_single_buy_sell_with_gain(self) -> None:
        """
        Verify a single buy then sell produces the expected gain.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1), quantity=5, amount="-50", isin="X"
            ),
            make_sell(
                day=date(year=2026, month=1, day=2), quantity=5, amount="75", isin="X"
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)

        assert sales[0].gain_loss == Decimal(value="25.00")

    def test_fifo_single_buy_sell_with_loss(self) -> None:
        """
        Verify a single buy then sell at a lower price produces a loss.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1), quantity=5, amount="-50", isin="X"
            ),
            make_sell(
                day=date(year=2026, month=1, day=2), quantity=5, amount="30", isin="X"
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)

        assert sales[0].gain_loss == Decimal(value="-20.00")

    def test_fifo_quantization_only_at_sale_boundary(self) -> None:
        """
        Verify intermediate costs round to cents only at the ``Sale``
        boundary.

        Returns:
            None.
        """

        # Buy 3 for EUR 10 in total (no fee) -> unit_cost = 10/3 =
        # 3.3333... Sell 2 -> acquisition_cost = 6.6666... quantized to
        # 6.67. Rounding the unit cost first would give 2 * 3.33 = 6.66.
        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1), quantity=3, amount="-10", isin="X"
            ),
            make_sell(
                day=date(year=2026, month=1, day=2), quantity=2, amount="5", isin="X"
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)

        assert sales[0].acquisition_cost == Decimal(value="6.67")
