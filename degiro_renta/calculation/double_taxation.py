"""
Double-taxation deduction for the withholdings taken abroad on
dividends (art. 80 LIRPF), capped by the treaty rate and by the average
effective rate of the savings base.
"""

# Standard libraries
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

# Own modules
from degiro_renta.calculation.dividends import foreign_withholdings
from degiro_renta.constants.fiscal import (
    DEFAULT_TREATY_CAP,
    RATE_QUANTIZE,
    VERIFIED_TREATY_CAPS,
)
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.income import DividendIncome
from degiro_renta.domain.money import to_cents


@dataclass(frozen=True, kw_only=True)
class ForeignCredit:
    """
    Double-taxation deduction for withholdings taken abroad (art. 80).

    Attributes:
        creditable: Part of them within the treaty cap, in EUR.
        deduction: Deduction applied to the quota, the lower of the
            creditable amount and the limit of art. 80.1.b, in EUR.
        excess: Withholding above the treaty cap, reclaimable at the
            source country, in EUR.
        unused_limit: Creditable amount that the limit of art. 80.1.b
            prevented from being deducted, in EUR.
        unverified_countries: Countries capped with the default rate.
    """

    creditable: Decimal
    deduction: Decimal
    excess: Decimal
    unused_limit: Decimal
    unverified_countries: tuple[str, ...]


def calculate_foreign_credit(
    dividends: list[DividendIncome], quota: Decimal, savings_total: Decimal
) -> ForeignCredit:
    """
    Compute the deduction for withholdings taken abroad.

    The limit of art. 80.1.b is the average effective rate of the
    savings base, expressed with two decimals without rounding, applied
    to the foreign dividends integrated in it (manual 2025, chapter
    18). The part of the savings base taxed abroad cannot exceed the
    base itself. Each dividend contributes at most the treaty share of
    its gross amount.

    Args:
        dividends: Dividends collected in the exercise.
        quota: Quota of the savings base before the deduction, in EUR.
        savings_total: Savings base of the exercise, in EUR.

    Returns:
        The deduction and the amounts that did not reach it.
    """

    foreign = [dividend for dividend in dividends if not dividend.domestic]

    withheld = foreign_withholdings(dividends=dividends)
    creditable = ZERO
    unverified: set[str] = set()

    for dividend in foreign:
        country = dividend.isin[:2]
        cap = VERIFIED_TREATY_CAPS.get(country)

        if cap is None:
            cap = DEFAULT_TREATY_CAP
            unverified.add(country)

        creditable += min(dividend.withholding_eur, cap * dividend.gross_eur)

    creditable = to_cents(value=creditable)
    taxed_abroad = min(sum((d.gross_eur for d in foreign), start=ZERO), savings_total)

    if savings_total <= 0 or taxed_abroad <= 0:
        limit = ZERO
    else:
        rate = (quota / savings_total * 100).quantize(
            exp=RATE_QUANTIZE, rounding=ROUND_DOWN
        )
        limit = to_cents(value=taxed_abroad * rate / 100)

    deduction = min(creditable, limit)

    return ForeignCredit(
        creditable=creditable,
        deduction=deduction,
        excess=to_cents(value=withheld - creditable),
        unused_limit=creditable - deduction,
        unverified_countries=tuple(sorted(unverified)),
    )
