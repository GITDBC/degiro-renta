"""
Tests of the two-month rule against the worked cases of the binding
consultations of the DGT on art. 33.5.f LIRPF, with their dates, units
and results. The documentation summarises each criterion with its
reference.

Attributes:
    ISIN: ISIN of the instrument every operation of the tests trades.
"""

# Standard libraries
from datetime import date
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta.domain.operations import Operation
from tests.conftest import make_buy, make_sell, wash_sales_of

ISIN: Final[str] = "ES0000000001"


class TestWashSaleDgt:
    """
    Tests of the DGT consultations V0913-08, V1117-21, V3282-18,
    V1760-23, V0571-21 and V1294-22, covering which units keep their
    loss, how repurchases are counted and when a definitive sale frees
    the pending losses.
    """

    def test_v0913_08_the_loss_that_is_deferred_is_the_one_of_the_last_units(
        self,
    ) -> None:
        """
        The units acquired first are the ones whose loss is imputed
        (V0913-08).

        1005 units sold on 15 February, 995 of them repurchased. The
        loss left out is the one of 95 units of January and 900 of
        February, 144,500 EUR, and the 10 units of January are imputed.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2026, month=1, day=1), units=105, price="950"),
                buy(day=date(year=2026, month=2, day=10), units=900, price="1000"),
                sell(day=date(year=2026, month=2, day=15), units=1005, price="850"),
                buy(day=date(year=2026, month=3, day=1), units=950, price="990"),
                buy(day=date(year=2026, month=3, day=10), units=15, price="980"),
                buy(day=date(year=2026, month=4, day=5), units=30, price="900"),
            ]
        )

        deferral = result.deferrals[0]

        assert deferral.repurchased_units == 995
        assert deferral.deferred_eur == Decimal(value="-144500.00")

    def test_v0913_08_a_definitive_sale_frees_the_oldest_pending_units(self) -> None:
        """
        The sale of 1 April is definitive for 955 of its 965 units
        (V0913-08).

        The 995 units counted on 15 February are not counted again, so
        only the 10 bought on 16 April are a repurchase. The 955
        definitive units free the loss of 95 units of January and 860 of
        February, 138,500 EUR; the sale defers the loss of the 10 units
        it repurchased, 300 EUR.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2026, month=1, day=1), units=105, price="950"),
                buy(day=date(year=2026, month=2, day=10), units=900, price="1000"),
                sell(day=date(year=2026, month=2, day=15), units=1005, price="850"),
                buy(day=date(year=2026, month=3, day=1), units=950, price="990"),
                buy(day=date(year=2026, month=3, day=10), units=15, price="980"),
                sell(day=date(year=2026, month=4, day=1), units=965, price="950"),
                buy(day=date(year=2026, month=4, day=5), units=30, price="900"),
                buy(day=date(year=2026, month=4, day=16), units=10, price="820"),
            ]
        )

        first, second = result.deferrals

        assert first.repurchased_units == 995
        assert second.repurchased_units == 10
        assert second.deferred_eur == Decimal(value="-300.00")
        assert [(r.units, r.released_eur) for r in result.releases] == [
            (955, Decimal(value="-138500.00"))
        ]
        assert [(p.units, p.deferred_eur) for p in result.pending] == [
            (50, Decimal(value="-6300.00"))
        ]

    def test_v0913_08_the_prior_purchases_are_capped_by_the_units_still_held(
        self,
    ) -> None:
        """
        120 units sold with 25 bought in the two months before
        (V0913-08).

        Only 5 remain held after the sale and 5 more are bought the day
        after, so 10 units are repurchased in all.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2026, month=1, day=1), units=100, price="100"),
                buy(day=date(year=2026, month=3, day=1), units=10, price="100"),
                buy(day=date(year=2026, month=4, day=1), units=15, price="85"),
                sell(day=date(year=2026, month=4, day=15), units=120, price="80"),
                buy(day=date(year=2026, month=4, day=16), units=5, price="81"),
            ]
        )

        assert result.deferrals[0].repurchased_units == 10

    def test_v1117_21_the_first_units_sold_keep_their_loss(self) -> None:
        """
        The loss that can be imputed is the one of the first units
        (V1117-21).

        1008 units bought first lose 2 EUR each and the 2000 bought
        later lose 4 EUR each. With 2000 units repurchased, the 1008
        first ones are imputed and the 8000 EUR loss of the other 2000
        is deferred.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2025, month=1, day=10), units=1008, price="10"),
                buy(day=date(year=2025, month=6, day=10), units=2000, price="12"),
                sell(day=date(year=2026, month=3, day=1), units=3008, price="8"),
                buy(day=date(year=2026, month=3, day=20), units=2000, price="8"),
            ]
        )

        assert result.deferrals[0].deferred_eur == Decimal(value="-8000.00")

    def test_v3282_18_a_purchase_counts_for_one_transmission_only(self) -> None:
        """
        Four sales after 15 February, each with its own purchase
        (V3282-18).

        The loss of 20 February takes the purchase of 15 March, the one
        of 26 March takes the 20 March one, and the sales of 31 March
        and 5 April take the 24 and 28 March ones, so none of them is
        definitive.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2026, month=2, day=5), units=4000, price="10"),
                sell(day=date(year=2026, month=2, day=8), units=4000, price="10.10"),
                buy(day=date(year=2026, month=2, day=15), units=4000, price="10"),
                sell(day=date(year=2026, month=2, day=20), units=2000, price="9.75"),
                buy(day=date(year=2026, month=3, day=15), units=2000, price="10"),
                buy(day=date(year=2026, month=3, day=20), units=2000, price="10"),
                buy(day=date(year=2026, month=3, day=24), units=2000, price="10"),
                sell(day=date(year=2026, month=3, day=26), units=2000, price="9.70"),
                buy(day=date(year=2026, month=3, day=28), units=2000, price="10"),
                sell(day=date(year=2026, month=3, day=31), units=2000, price="10.20"),
                buy(day=date(year=2026, month=4, day=1), units=2000, price="10"),
                sell(day=date(year=2026, month=4, day=5), units=2000, price="10.05"),
            ]
        )

        assert [d.repurchase_dates for d in result.deferrals] == [
            (date(year=2026, month=3, day=15),),
            (date(year=2026, month=3, day=20),),
        ]
        assert [d.deferred_eur for d in result.deferrals] == [
            Decimal(value="-500.00"),
            Decimal(value="-600.00"),
        ]
        assert result.releases == ()

    def test_v1760_23_each_definitive_sale_frees_the_oldest_pending_loss(self) -> None:
        """
        Three sales in July free the losses of four in May and June
        (V1760-23).

        The sale of 2000 frees the 800 EUR of 5 May, the one of 3000
        frees the 500 EUR of 9 May and the one of 990 frees 990 of the
        3000 units of 10 May. The 10 units left in hand keep the rest
        pending.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2022, month=5, day=4), units=6000, price="10"),
                sell(day=date(year=2022, month=5, day=5), units=2000, price="9.60"),
                buy(day=date(year=2022, month=5, day=6), units=5000, price="10"),
                sell(
                    day=date(year=2022, month=5, day=9),
                    units=3000,
                    price="9.8333333333333333",
                ),
                sell(
                    day=date(year=2022, month=5, day=10),
                    units=3000,
                    price="9.7666666666666667",
                ),
                buy(day=date(year=2022, month=6, day=10), units=3000, price="10"),
                sell(
                    day=date(year=2022, month=6, day=17),
                    units=3000,
                    price="9.9333333333333333",
                ),
                buy(day=date(year=2022, month=6, day=20), units=3000, price="10"),
                sell(day=date(year=2022, month=7, day=19), units=2000, price="9.875"),
                sell(
                    day=date(year=2022, month=7, day=20),
                    units=3000,
                    price="9.9333333333333333",
                ),
                sell(
                    day=date(year=2022, month=7, day=21),
                    units=990,
                    price="9.9494949494949495",
                ),
            ]
        )

        assert [d.deferred_eur for d in result.deferrals] == [
            Decimal(value="-800.00"),
            Decimal(value="-500.00"),
            Decimal(value="-700.00"),
            Decimal(value="-200.00"),
        ]
        assert [(r.release_date, r.units) for r in result.releases] == [
            (date(year=2022, month=7, day=19), 2000),
            (date(year=2022, month=7, day=20), 3000),
            (date(year=2022, month=7, day=21), 990),
        ]
        assert [r.released_eur for r in result.releases[:2]] == [
            Decimal(value="-800.00"),
            Decimal(value="-500.00"),
        ]
        assert result.releases[2].released_eur == Decimal(value="-231.00")

    def test_v0571_21_a_sale_with_a_purchase_the_same_day_frees_nothing(self) -> None:
        """
        The sale of 11 August has 7000 units bought that day (V0571-21).

        It is not definitive, so it frees nothing; the sale of 25
        December frees the 800 EUR of 5 July and 1000 of the 3000 units
        of 8 July.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2020, month=7, day=4), units=6000, price="10"),
                sell(day=date(year=2020, month=7, day=5), units=2000, price="9.60"),
                buy(day=date(year=2020, month=7, day=6), units=5000, price="10"),
                sell(
                    day=date(year=2020, month=7, day=8),
                    units=3000,
                    price="9.8333333333333333",
                ),
                sell(
                    day=date(year=2020, month=7, day=9),
                    units=3000,
                    price="9.7666666666666667",
                ),
                buy(day=date(year=2020, month=8, day=10), units=3000, price="10"),
                sell(day=date(year=2020, month=8, day=11), units=2000, price="10"),
                buy(day=date(year=2020, month=8, day=11), units=7000, price="10"),
                sell(
                    day=date(year=2020, month=12, day=25),
                    units=3000,
                    price="9.9333333333333333",
                ),
            ]
        )

        assert [r.release_date for r in result.releases] == [
            date(year=2020, month=12, day=25)
        ] * 2
        assert [r.units for r in result.releases] == [2000, 1000]
        assert result.releases[0].released_eur == Decimal(value="-800.00")

    def test_v1294_22_the_units_not_repurchased_are_the_definitive_ones(self) -> None:
        """
        18,000 units sold with 10,000 bought two months before
        (V1294-22).

        The other 8000 are definitive, which frees the loss deferred in
        2020 for 5000 units, in the exercise of this sale.

        Returns:
            None.
        """

        result = wash_sales_of(
            operations=[
                buy(day=date(year=2008, month=1, day=10), units=18000, price="10"),
                buy(day=date(year=2020, month=12, day=18), units=5000, price="10"),
                sell(day=date(year=2020, month=12, day=31), units=5000, price="9.5"),
                buy(day=date(year=2021, month=10, day=28), units=10000, price="9"),
                sell(day=date(year=2021, month=12, day=21), units=18000, price="8"),
            ]
        )

        assert result.deferrals[0].transfer_date == date(year=2020, month=12, day=31)
        assert result.deferrals[0].repurchased_units == 5000
        assert [(r.release_date, r.units) for r in result.releases] == [
            (date(year=2021, month=12, day=21), 5000)
        ]
        assert result.deferrals[1].repurchased_units == 10000


def buy(day: date, units: int, price: str) -> Operation:
    """
    Build a purchase of ``units`` at ``price`` each, with no fees.

    Args:
        day: Date of the operation.
        units: Units bought.
        price: Unit price in EUR, in decimal notation.

    Returns:
        The purchase, with its amount negative in EUR.
    """

    return make_buy(
        day=day,
        quantity=units,
        amount=str(object=-Decimal(value=price) * units),
        isin=ISIN,
    )


def sell(day: date, units: int, price: str) -> Operation:
    """
    Build a sale of ``units`` at ``price`` each, with no fees.

    Args:
        day: Date of the operation.
        units: Units sold.
        price: Unit price in EUR, in decimal notation.

    Returns:
        The sale, with its amount positive in EUR.
    """

    return make_sell(
        day=day,
        quantity=units,
        amount=str(object=Decimal(value=price) * units),
        isin=ISIN,
    )
