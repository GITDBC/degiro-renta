"""
Totals of the dividends of an exercise and of their Spanish and foreign
withholdings, which the return treats differently.
"""

# Standard libraries
from collections.abc import Sequence
from decimal import Decimal

# Own modules
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.income import DividendIncome


def total_dividend_income(dividends: Sequence[DividendIncome]) -> Decimal:
    """
    Add up the gross dividend income of the exercise.

    Args:
        dividends: Dividends collected in the exercise.

    Returns:
        Sum of the gross amounts in EUR.
    """

    return sum((dividend.gross_eur for dividend in dividends), start=ZERO)


def domestic_withholdings(dividends: Sequence[DividendIncome]) -> Decimal:
    """
    Add up the Spanish withholdings, which are a payment on account.

    Only these subtract from the resulting quota. They are withheld on
    account of the same tax being settled (art. 99 LIRPF) and art. 79
    subtracts them to reach the cuota diferencial.

    Args:
        dividends: Dividends collected in the exercise.

    Returns:
        Sum of the Spanish withholdings in EUR, as a positive amount.
    """

    return sum(
        (dividend.withholding_eur for dividend in dividends if dividend.domestic),
        start=ZERO,
    )


def foreign_withholdings(dividends: Sequence[DividendIncome]) -> Decimal:
    """
    Add up the withholdings practised abroad, which are not a payment
    on account.

    A foreign tax is not an advance of the Spanish one. It gives the
    right to the double-taxation deduction of art. 80 LIRPF, capped by
    the treaty rate and by the average effective rate of the return
    (``calculation.double_taxation``).

    Args:
        dividends: Dividends collected in the exercise.

    Returns:
        Sum of the foreign withholdings in EUR, as a positive amount.
    """

    return sum(
        (dividend.withholding_eur for dividend in dividends if not dividend.domestic),
        start=ZERO,
    )
