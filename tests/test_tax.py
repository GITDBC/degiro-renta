"""
Tests of the IRPF quota on the savings base and of the net return of
the report.

Attributes:
    EXPECTED_BRACKETS_10K: Brackets active for a savings base of 10,000
        EUR.
    EXPECTED_BRACKETS_60K: Brackets active for a savings base of 60,000
        EUR.
    EXPECTED_BRACKETS_TOP: Brackets active for a savings base of
        400,000 EUR, which reaches the top bracket.
    BOE_QUOTA_AT_CUT: Quota already accumulated at each cut of the
        savings scale, from the "Cuota íntegra" column of art. 66.1
        (state) and art. 76 (autonomic) LIRPF in the BOE text
        consolidated on 18-11-2026. Both articles carry the same table,
        so the tool's combined scale must give twice each figure.
"""

# Standard libraries
from decimal import Decimal
from typing import Final

# 3pps
import pytest

# Own modules
from degiro_renta import build_report_data
from degiro_renta.calculation.tax import calculate_irpf_quota
from tests.conftest import make_dividend, make_sale, make_statement

EXPECTED_BRACKETS_10K: Final[int] = 2
EXPECTED_BRACKETS_60K: Final[int] = 3
EXPECTED_BRACKETS_TOP: Final[int] = 5

BOE_QUOTA_AT_CUT: Final[tuple[tuple[Decimal, Decimal], ...]] = (
    (Decimal(value="6000"), Decimal(value="570")),
    (Decimal(value="50000"), Decimal(value="5190")),
    (Decimal(value="200000"), Decimal(value="22440")),
    (Decimal(value="300000"), Decimal(value="35940")),
)


class TestTax:
    """
    Tests of the IRPF quota at each cut of the savings scale, as the
    sum of the state and the autonomic scales, and of the net return
    when the exercise closes with a loss.
    """

    @pytest.mark.parametrize(
        argnames="total",
        argvalues=[Decimal(value=0), Decimal(value="-50"), Decimal(value="-0.01")],
    )
    def test_no_gain_returns_empty_list(self, total: Decimal) -> None:
        """
        Verify a zero or negative savings base produces an empty
        breakdown.

        Args:
            total: Savings base to break down.

        Returns:
            None.
        """

        assert calculate_irpf_quota(savings_base=total) == []

    @pytest.mark.parametrize(
        argnames=("total", "n_brackets", "expected_quota", "expected_last_bracket"),
        argvalues=[
            # exact boundary bracket 1
            pytest.param(
                Decimal(value="6000"),
                1,
                Decimal(value="1140.00"),
                None,
                id="boundary-bracket-1",
            ),
            # barely crosses to bracket 2
            # (0.01*0.21 = 0.0021 -> quantize 0.00)
            pytest.param(
                Decimal(value="6000.01"),
                2,
                Decimal(value="1140.00"),
                None,
                id="crosses-bracket-2",
            ),
            # exact boundary bracket 2
            # (6000@19 + 44000@21 = 1140 + 9240)
            pytest.param(
                Decimal(value="50000"),
                2,
                Decimal(value="10380.00"),
                None,
                id="boundary-bracket-2",
            ),
            # exact boundary bracket 3 (+150000@23 = 34500)
            pytest.param(
                Decimal(value="200000"),
                3,
                Decimal(value="44880.00"),
                None,
                id="boundary-bracket-3",
            ),
            # exact boundary bracket 4 (+100000@27 = 27000)
            pytest.param(
                Decimal(value="300000"),
                4,
                Decimal(value="71880.00"),
                None,
                id="boundary-bracket-4",
            ),
            # barely crosses to bracket 5
            # (0.01*0.30 = 0.003 -> quantize 0.00)
            pytest.param(
                Decimal(value="300000.01"),
                5,
                Decimal(value="71880.00"),
                None,
                id="crosses-bracket-5",
            ),
            # 100 EUR stays in the first bracket: 100 @ 19% = 19.00
            pytest.param(
                Decimal(value="100"),
                1,
                Decimal(value="19.00"),
                (Decimal(value="0.19"), Decimal(value="100.00")),
                id="single-bracket-100",
            ),
            # 6000 EUR fills the first bracket without opening the
            # second
            pytest.param(
                Decimal(value="6000"),
                1,
                Decimal(value="1140.00"),
                (Decimal(value="0.19"), Decimal(value="6000.00")),
                id="first-bracket-limit-6000",
            ),
            # 6000 @ 19% = 1140 + 4000 @ 21% = 840 -> 1980
            pytest.param(
                Decimal(value="10000"),
                EXPECTED_BRACKETS_10K,
                Decimal(value="1980.00"),
                (Decimal(value="0.21"), Decimal(value="4000.00")),
                id="two-brackets-10000",
            ),
            # 6000@19 + 44000@21 + 10000@23 = 1140 + 9240 + 2300 = 12680
            pytest.param(
                Decimal(value="60000"),
                EXPECTED_BRACKETS_60K,
                Decimal(value="12680.00"),
                None,
                id="three-brackets-60000",
            ),
        ],
    )
    def test_irpf_bracket_boundaries(
        self,
        total: Decimal,
        n_brackets: int,
        expected_quota: Decimal,
        expected_last_bracket: tuple[Decimal, Decimal] | None,
    ) -> None:
        """
        Verify bracket count and total quota at each savings-bracket
        boundary.

        Args:
            total: Savings base to break down.
            n_brackets: Number of brackets expected to be active.
            expected_quota: Total quota expected over every bracket.
            expected_last_bracket: Rate and base expected on the last
                active bracket, when the case pins them down.

        Returns:
            None.
        """

        breakdown = calculate_irpf_quota(savings_base=total)

        assert len(breakdown) == n_brackets
        assert sum(bracket.quota for bracket in breakdown) == expected_quota

        if expected_last_bracket is not None:
            expected_rate, expected_base = expected_last_bracket
            assert breakdown[-1].rate == expected_rate
            assert breakdown[-1].base == expected_base

    @pytest.mark.parametrize(
        argnames=("base", "quota_per_scale"), argvalues=BOE_QUOTA_AT_CUT
    )
    def test_the_scale_is_the_state_scale_plus_the_autonomic_one(
        self, base: Decimal, quota_per_scale: Decimal
    ) -> None:
        """
        At every cut the quota is the sum of arts. 66.1 and 76 LIRPF.

        Args:
            base: Savings base at a cut of the scale.
            quota_per_scale: Quota accumulated at that cut by one scale
                alone.

        Returns:
            None.
        """

        breakdown = calculate_irpf_quota(savings_base=base)

        assert sum(bracket.quota for bracket in breakdown) == 2 * quota_per_scale

    def test_above_the_last_cut_each_scale_charges_15_percent(self) -> None:
        """
        Over 300,000 euros the state and the autonomic scales charge 15%
        each.

        Returns:
            None.
        """

        breakdown = calculate_irpf_quota(savings_base=Decimal(value="400000"))
        expected = 2 * Decimal(value="35940") + Decimal(value="100000") * 2 * Decimal(
            value="0.15"
        )

        assert sum(bracket.quota for bracket in breakdown) == expected

    def test_last_bracket_without_upper(self) -> None:
        """
        Verify the last active bracket (>300,000) leaves ``upper=None``.

        Returns:
            None.
        """

        breakdown = calculate_irpf_quota(savings_base=Decimal(value="400000"))

        assert breakdown[-1].upper is None
        assert breakdown[-1].rate == Decimal(value="0.30")

    def test_top_bracket_quota_400000(self) -> None:
        """
        Verify the full quota when the top 30% bracket is active.

        Returns:
            None.
        """

        # 71,880 (first four brackets) + 100,000 @ 30% = 101,880.00.
        breakdown = calculate_irpf_quota(savings_base=Decimal(value="400000"))

        assert len(breakdown) == EXPECTED_BRACKETS_TOP
        assert sum(bracket.quota for bracket in breakdown) == Decimal(value="101880.00")

    def test_negative_total_has_no_quota_but_shows_the_loss_as_net_return(self) -> None:
        """
        A net loss produces no IRPF quota but the account did lose
        money.

        The net return is the realized result before taxes, so it is
        shown with the loss even though there is no base to tax.

        Returns:
            None.
        """

        sales = [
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

        report = build_report_data(sales=sales, statement=make_statement())

        assert report.irpf_quota is None
        assert report.net_return == Decimal(value="-50.00")

    def test_a_loss_offset_by_dividends_shows_the_full_realized_loss(self) -> None:
        """
        The net return must not be built on the taxable base after the
        offset.

        A 1000 EUR loss against 100 EUR of dividends leaves a base of 75
        EUR after the 25% limit, but the account lost 900 EUR before tax
        and the quota of the 75 EUR base is 14.25 EUR, so the return is
        -914.25.

        Returns:
            None.
        """

        sales = [
            make_sale(
                year=2026,
                gain_loss="-1000.00",
                month=3,
                day=1,
                isin="IE0000000099",
                product="TEST",
                quantity=10,
                acquisition_cost="1000.00",
            )
        ]
        statement = make_statement(dividends=[make_dividend(year=2026, gross="100.00")])

        report = build_report_data(sales=sales, statement=statement)

        assert report.savings_base.total == Decimal(value="75.00")
        assert report.net_return == Decimal(value="-914.25")
