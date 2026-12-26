"""
Tests of the two-month rule of art. 33.5.f LIRPF, which defers the
loss of a sale when homogeneous securities are bought back.
"""

# Standard libraries
from datetime import date
from decimal import Decimal

# 3pps
import pytest

# Own modules
from degiro_renta import calculate_fifo
from degiro_renta.calculation.wash_sale import (
    add_months,
    detect_wash_sales,
    wash_sale_adjustments,
)
from degiro_renta.domain.operations import OperationType
from tests.conftest import make_buy, make_operation, make_sell


class TestWashSale:
    """
    Tests of the two-month window, of the share of a loss that is
    deferred and of its release at a later definitive transmission.
    """

    @pytest.mark.parametrize(
        ("start", "months", "expected"),
        [
            (date(2026, 3, 15), -2, date(2026, 1, 15)),
            (date(2026, 3, 15), 2, date(2026, 5, 15)),
            (date(2026, 1, 15), -2, date(2025, 11, 15)),
            (date(2026, 11, 15), 2, date(2027, 1, 15)),
            # The day is clamped when the target month is shorter, so
            # the window never lands on a date that does not exist.
            (date(2026, 4, 30), -2, date(2026, 2, 28)),
            (date(2026, 12, 31), 2, date(2027, 2, 28)),
        ],
    )
    def test_the_window_moves_by_whole_months(
        self, start: date, months: int, expected: date
    ) -> None:
        """
        Two months means the same day two months over, clamped to the
        month.

        Args:
            start: Date to move.
            months: Months to add; negative moves backwards.
            expected: Date expected after the move.

        Returns:
            None.
        """

        assert add_months(start, months) == expected

    def test_a_repurchase_defers_the_loss_while_the_units_are_held(self) -> None:
        """
        Buying back within two months keeps the loss out of the year.

        The 100 units bought back are still held after the sale, so the
        whole loss is deferred and kept as pending until they are
        transmitted.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 100, "-5000", "0", day=1),
            make_sell("ES0000000001", 100, "4000", "0", day=15),
            make_buy("ES0000000001", 100, "-4200", "0", day=20),
        ]
        sales, _ = calculate_fifo(operations)

        result = detect_wash_sales(sales, operations)

        assert len(result.deferrals) == 1
        deferral = result.deferrals[0]
        assert deferral.transfer_date == date(2026, 1, 15)
        assert deferral.repurchased_units == 100
        assert deferral.deferred_eur == Decimal("-1000.00")
        assert deferral.repurchase_dates == (date(2026, 1, 20),)
        assert result.releases == ()
        assert result.pending[0].isin == "ES0000000001"
        assert result.pending[0].units == 100
        assert wash_sale_adjustments(result) == (
            (date(2026, 1, 15), "ES0000000001", Decimal("1000.00")),
        )

    def test_a_loss_without_a_repurchase_is_not_deferred(self) -> None:
        """
        A loss with no purchase inside the window is simply deductible.

        The single purchase before the sale is also excluded. It was the
        only one in its window and no security was held when that window
        opened.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 100, "-5000", "0", day=1),
            make_sell("ES0000000001", 100, "4000", "0", day=15),
        ]
        sales, _ = calculate_fifo(operations)

        result = detect_wash_sales(sales, operations)

        assert result.deferrals == ()
        assert result.pending == ()

    def test_a_gain_is_never_deferred(self) -> None:
        """
        The rule defers losses only; a profitable sale raises nothing.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 100, "-4000", "0", day=1),
            make_sell("ES0000000001", 100, "5000", "0", day=15),
            make_buy("ES0000000001", 100, "-5200", "0", day=20),
        ]
        sales, _ = calculate_fifo(operations)

        assert detect_wash_sales(sales, operations).deferrals == ()

    def test_a_closed_position_imputes_the_loss_in_full(self) -> None:
        """
        Nothing repurchased is still held, so there is nothing to defer.

        Manual chapter 11 states that, when no homogeneous security
        remains after the transmission, the loss is imputed in full in
        the year it was made.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 10, "-500", "0", day=1),
            make_buy("ES0000000001", 10, "-100", "0", day=10),
            make_sell("ES0000000001", 20, "800", "0", day=20),
        ]
        sales, _ = calculate_fifo(operations)

        result = detect_wash_sales(sales, operations)

        assert result.deferrals == ()
        assert result.pending == ()

    def test_only_the_repurchased_share_is_deferred(self) -> None:
        """
        When fewer units are bought back than sold, only they are
        deferred.

        Thirty of the one hundred units sold are repurchased and held,
        so thirty percent of the loss is deferred.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 100, "-5000", "0", day=1),
            make_sell("ES0000000001", 100, "4000", "0", day=15),
            make_buy("ES0000000001", 30, "-1260", "0", day=20),
        ]
        sales, _ = calculate_fifo(operations)

        deferral = detect_wash_sales(sales, operations).deferrals[0]

        assert deferral.repurchased_units == 30
        assert deferral.deferred_eur == Decimal("-300.00")

    def test_repurchases_count_once_per_transmission_not_per_line(self) -> None:
        """
        Two loss lines of one sale share the same repurchased units.

        Forty and sixty units were bought on two days and sold together;
        the thirty units bought back are counted once, so 30% of the
        1000 EUR loss is deferred, not 30% of each line.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 40, "-2000", "0", day=1),
            make_buy("ES0000000001", 60, "-3000", "0", day=2),
            make_sell("ES0000000001", 100, "4000", "0", day=15),
            make_buy("ES0000000001", 30, "-1260", "0", day=20),
        ]
        sales, _ = calculate_fifo(operations)

        result = detect_wash_sales(sales, operations)

        assert sales[0].gain_loss == Decimal("-1000")
        assert result.deferrals[0].deferred_eur == Decimal("-300.00")

    def test_repurchases_are_matched_to_the_units_sold_in_loss(self) -> None:
        """
        A winning sale can still carry a loss line that the rule defers.

        The first lot lost 100 EUR on 10 units; five units were
        repurchased, so the loss of five units in loss is deferred: half
        of it. The gain of the other lot is never deferred, and FIFO
        identifies which units were transmitted (manual chapter 11,
        section C).

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 10, "-500", "0", day=1),
            make_buy("ES0000000001", 10, "-100", "0", day=10),
            make_sell("ES0000000001", 20, "800", "0", day=20),
            make_buy("ES0000000001", 5, "-200", "0", day=25),
        ]
        sales, _ = calculate_fifo(operations)

        deferral = detect_wash_sales(sales, operations).deferrals[0]

        assert sales[0].gain_loss == Decimal("200")
        assert deferral.repurchased_units == 5
        assert deferral.deferred_eur == Decimal("-50.00")

    def test_another_isin_bought_in_the_window_does_not_count(self) -> None:
        """
        Only homogeneous securities defer a loss, not any purchase.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 100, "-5000", "0", day=1),
            make_sell("ES0000000001", 100, "4000", "0", day=15),
            make_buy("ES0000000002", 100, "-4200", "0", day=20),
        ]
        sales, _ = calculate_fifo(operations)

        assert detect_wash_sales(sales, operations).deferrals == ()

    def test_the_pending_loss_is_released_at_a_definitive_transmission(self) -> None:
        """
        A later sale with no purchase in its window imputes the deferred
        loss.

        The sale in June has no purchase within two months of it, so it
        is definitive. The 1000 EUR deferred in January is imputed on
        that day.

        Returns:
            None.
        """

        operations = [
            make_buy("ES0000000001", 100, "-5000", "0", day=1),
            make_sell("ES0000000001", 100, "4000", "0", day=15),
            make_buy("ES0000000001", 100, "-4200", "0", day=20),
            make_operation(date(2026, 6, 1), OperationType.SELL, 100, "4300"),
        ]
        sales, _ = calculate_fifo(operations)

        result = detect_wash_sales(sales, operations)

        assert len(result.releases) == 1
        assert result.releases[0].release_date == date(2026, 6, 1)
        assert result.releases[0].transfer_date == date(2026, 1, 15)
        assert result.releases[0].released_eur == Decimal("-1000.00")
        assert result.pending == ()
