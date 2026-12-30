"""
Rounding helpers shared by every fiscal figure.
"""

# Standard libraries
from decimal import ROUND_HALF_UP, Decimal

# Own modules
from degiro_renta.constants.money import CENT


def to_cents(value: Decimal) -> Decimal:
    """
    Round an amount to the cent, half up.

    Args:
        value: Amount to round.

    Returns:
        The amount with two decimals.
    """

    return value.quantize(exp=CENT, rounding=ROUND_HALF_UP)


def percentage_of(part: Decimal, whole: Decimal) -> Decimal | None:
    """
    Express an amount as a percentage of another, to two decimals.

    Args:
        part: Amount to express.
        whole: Amount it is measured against.

    Returns:
        The percentage rounded half up, or ``None`` when ``whole`` is
        zero and there is nothing to measure against.
    """

    if whole == 0:
        return None

    return to_cents(value=part / whole * 100)
