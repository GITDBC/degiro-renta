"""
Tests of the declared lines of a sale, one per acquisition date.

Attributes:
    EXPECTED_LINES: Lines of a sale that consumes three purchase days.
    MERGED_LINES: Lines of a sale whose purchases share one day.
"""

# Standard libraries
from datetime import date
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta import calculate_fifo
from tests.conftest import make_buy, make_sell

EXPECTED_LINES: Final[int] = 3
MERGED_LINES: Final[int] = 1


class TestDeclarationLines:
    """
    Tests of how a sale splits into the lines of the return, how those
    lines are rounded and how each one carries its own gain or loss.
    """

    def test_sale_splits_into_one_line_per_acquisition_date(self) -> None:
        """
        A sale consuming three purchase days yields three declared
        lines.

        The return asks for the acquisition date of every transferred
        element, so the detail cannot be collapsed into a single cost.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-100.00",
                fee="-1.00",
            ),
            make_buy(
                day=date(year=2026, month=1, day=5),
                quantity=10,
                amount="-120.00",
                fee="-1.00",
            ),
            make_buy(
                day=date(year=2026, month=1, day=9),
                quantity=10,
                amount="-140.00",
                fee="-1.00",
            ),
            make_sell(
                day=date(year=2026, month=1, day=20),
                quantity=30,
                amount="450.00",
                fee="-3.00",
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)
        matches = sales[0].matches

        assert len(matches) == EXPECTED_LINES
        assert [match.acquisition_date for match in matches] == [
            date(year=2026, month=1, day=1),
            date(year=2026, month=1, day=5),
            date(year=2026, month=1, day=9),
        ]
        assert [match.quantity for match in matches] == [10, 10, 10]

    def test_same_day_purchases_merge_into_one_line(self) -> None:
        """
        Two executions of the same day become a single declared line.

        Degiro splits a partially filled order into several rows, but
        the acquisition date is the same, so the return needs only one
        line.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-100.00",
                fee="-1.00",
            ),
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=5,
                amount="-50.00",
                fee="-1.00",
            ),
            make_sell(
                day=date(year=2026, month=1, day=20),
                quantity=15,
                amount="200.00",
                fee="-2.00",
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)
        matches = sales[0].matches

        assert len(matches) == MERGED_LINES
        assert matches[0].quantity == 15
        assert matches[0].acquisition_cost == Decimal(value="152.00")

    def test_declared_lines_reconcile_with_the_sale_totals(self) -> None:
        """
        The lines add up to the sale within the rounding of each line.

        Each line is rounded to the cent on its own and the sale rounds
        its exact total once, so the sums can differ by a few cents
        (here 33.33 against 33.32), but every unit sold is in exactly
        one line.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=3,
                amount="-10.00",
                fee="-0.01",
            ),
            make_buy(
                day=date(year=2026, month=1, day=2),
                quantity=3,
                amount="-10.00",
                fee="-0.01",
            ),
            make_buy(
                day=date(year=2026, month=1, day=3),
                quantity=3,
                amount="-10.00",
                fee="-0.01",
            ),
            make_sell(
                day=date(year=2026, month=1, day=20),
                quantity=9,
                amount="33.33",
                fee="-0.01",
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)
        sale = sales[0]

        transfer_total = sum(match.transfer_value for match in sale.matches)
        acquisition_total = sum(match.acquisition_cost for match in sale.matches)

        assert sum(match.quantity for match in sale.matches) == sale.quantity
        assert abs(transfer_total - sale.transfer_value) <= Decimal(value="0.02")
        assert abs(acquisition_total - sale.acquisition_cost) <= Decimal(value="0.02")

    def test_line_gain_loss_is_derived_from_its_own_values(self) -> None:
        """
        Each line reports the gain of its own acquisition date.

        A cheap lot and an expensive one bought for the same sale can
        give opposite signs, which is what triggers the two-month
        review.

        Returns:
            None.
        """

        ops = [
            make_buy(
                day=date(year=2026, month=1, day=1),
                quantity=10,
                amount="-200.00",
                fee="0.00",
            ),
            make_buy(
                day=date(year=2026, month=1, day=5),
                quantity=10,
                amount="-100.00",
                fee="0.00",
            ),
            make_sell(
                day=date(year=2026, month=1, day=20),
                quantity=20,
                amount="320.00",
                fee="0.00",
            ),
        ]

        sales, _ = calculate_fifo(operations=ops)
        first, second = sales[0].matches

        assert first.gain_loss == Decimal(value="-40.00")
        assert second.gain_loss == Decimal(value="60.00")
        assert sales[0].gain_loss == Decimal(value="20.00")
