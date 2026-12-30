"""
Quota of the IRPF over the savings base, broken down by bracket of the
savings scale.
"""

# Standard libraries
from collections.abc import Sequence
from decimal import Decimal

# Own modules
from degiro_renta.constants.fiscal import SAVINGS_SCALE
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.money import to_cents
from degiro_renta.domain.savings import TaxBracket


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

    for upper, rate in SAVINGS_SCALE:
        base = (savings_base if upper is None else min(savings_base, upper)) - lower
        breakdown.append(
            TaxBracket(
                lower=to_cents(value=lower),
                upper=to_cents(value=upper) if upper is not None else None,
                rate=rate,
                base=to_cents(value=base),
                quota=to_cents(value=base * rate),
            )
        )

        if upper is None or savings_base <= upper:
            break

        lower = upper

    return breakdown


def total_quota(brackets: Sequence[TaxBracket]) -> Decimal:
    """
    Add up the quota of every applied bracket.

    Args:
        brackets: Bracket breakdown over the savings base.

    Returns:
        Total estimated quota in EUR, zero when no bracket applies.
    """

    return sum((bracket.quota for bracket in brackets), start=ZERO)
