"""
Savings scale of the IRPF and the quota it gives over the savings
base, broken down by bracket.

Attributes:
    SavingsScale: Upper bound of each bracket, ``None`` for the last
        one, and its rate.
    SAVINGS_SCALE: Savings scale in force since 2025 (Ley 7/2024), the
        state scale plus the autonomic one, both fixed by state law
        (arts. 66 and 76 LIRPF) for every region of the common regime.
        The personal and family minimum (art. 56) is not applied, so
        the quota is an estimate.
"""

# Standard libraries
from collections.abc import Sequence
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta.domain.money import ZERO, to_cents
from degiro_renta.domain.savings import TaxBracket

type SavingsScale = tuple[tuple[Decimal | None, Decimal], ...]

SAVINGS_SCALE: Final[SavingsScale] = (
    (Decimal("6000"), Decimal("0.19")),
    (Decimal("50000"), Decimal("0.21")),
    (Decimal("200000"), Decimal("0.23")),
    (Decimal("300000"), Decimal("0.27")),
    (None, Decimal("0.30")),
)


def calculate_irpf_quota(savings_base: Decimal) -> list[TaxBracket]:
    """
    Break down the IRPF quota by savings-base brackets.

    The base must already integrate every savings-base item (dividends
    and other rendimientos del capital mobiliario plus capital
    gains), since arts. 66 and 76 LIRPF apply the progressive scale to
    their total rather than to each item separately.

    Args:
        savings_base: Savings base of the exercise, in EUR.

    Returns:
        Applied brackets with their base and quota, empty when
        ``savings_base`` is not positive.
    """

    if savings_base <= 0:
        return []

    breakdown: list[TaxBracket] = []
    lower = ZERO
    remaining = savings_base

    for upper, rate in SAVINGS_SCALE:
        width = (upper - lower) if upper is not None else remaining
        bracket_base = min(remaining, width)

        if bracket_base <= 0:
            break

        breakdown.append(
            TaxBracket(
                lower=to_cents(lower),
                upper=to_cents(upper) if upper is not None else None,
                rate=rate,
                base=to_cents(bracket_base),
                quota=to_cents(bracket_base * rate),
            )
        )
        remaining -= bracket_base
        lower = upper if upper is not None else lower

        if remaining <= 0:
            break

    return breakdown


def total_quota(brackets: Sequence[TaxBracket]) -> Decimal:
    """
    Add up the quota of every applied bracket.

    Args:
        brackets: Bracket breakdown over the savings base.

    Returns:
        Total estimated quota in EUR, zero when no bracket applies.
    """

    return sum((bracket.quota for bracket in brackets), ZERO)
