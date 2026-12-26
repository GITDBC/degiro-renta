"""
Currency exchange legs of the statement, added up, turned into the rate
they imply or paired into conversions.
"""

# Standard libraries
import logging
from collections import defaultdict
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta.domain.currency import CurrencyConversion
from degiro_renta.domain.money import EUR, ZERO
from degiro_renta.parsing.descriptions import EXCHANGE_DESCRIPTION
from degiro_renta.parsing.rows import AccountRow
from degiro_renta.parsing.values import parse_date

_LOGGER: Final[logging.Logger] = logging.getLogger(__name__)


def sum_exchange_eur_legs(rows: list[AccountRow]) -> Decimal | None:
    """
    Add up every ``Cambio de Divisa`` row denominated in EUR of an
    operation group. Degiro emits one exchange pair per execution, so an
    order filled in several tranches carries several EUR legs and taking
    only the first would understate the consideration.

    Args:
        rows: Rows of a single group, sharing an order ID or a
            ``(date, time, ISIN)`` key.

    Returns:
        Sum of the EUR exchange legs, or ``None`` when the group has
        none.
    """

    legs = [
        row["variation"]
        for row in rows
        if EXCHANGE_DESCRIPTION in row["description"] and row["currency"] == EUR
    ]

    if not legs:
        return None

    return sum(legs, ZERO)


def implied_exchange_rate(rows: list[AccountRow]) -> Decimal | None:
    """
    Compute the euros per foreign unit implied by an exchange pair.

    Taking the rate from the two legs the broker actually moved needs no
    external source and stays consistent with the euro figures of the
    rest of the report.

    Args:
        rows: Rows of a single group, sharing an order ID or a
            ``(date, time, ISIN)`` key.

    Returns:
        Euros per unit of the foreign currency, or ``None`` when the
        group holds no usable exchange pair.
    """

    eur_leg = ZERO
    foreign_leg = ZERO

    for row in rows:
        if EXCHANGE_DESCRIPTION not in row["description"]:
            continue

        if row["currency"] == EUR:
            eur_leg += abs(row["variation"])
        else:
            foreign_leg += abs(row["variation"])

    if not eur_leg or not foreign_leg:
        return None

    return eur_leg / foreign_leg


def pair_currency_conversions(rows: list[AccountRow]) -> list[CurrencyConversion]:
    """
    Pair the legs of the currency exchanges of a set of rows. An
    exchange with only one of its two legs cannot be valued, so it is
    left out with a warning instead of in silence.

    Args:
        rows: Rows holding exchange legs, from one group or from the
            statement at large.

    Returns:
        One conversion per ``(date, time)`` that has both legs, in the
        order the dates appear.

    Raises:
        ValueError: If the date of a row is not valid.
    """

    legs: dict[tuple[str, str], list[AccountRow]] = defaultdict(list)

    for row in rows:
        if EXCHANGE_DESCRIPTION in row["description"]:
            legs[(row["date"], row["time"])].append(row)

    conversions: list[CurrencyConversion] = []

    for (day, time), pair in legs.items():
        eur = next((row for row in pair if row["currency"] == EUR), None)
        foreign = next((row for row in pair if row["currency"] != EUR), None)

        if eur is None or foreign is None:
            leg = pair[0]
            _LOGGER.warning(
                "El cambio de divisa del %s a las %s solo tiene la fila de "
                "%s %s del extracto, así que no se calcula su ganancia ni su "
                "pérdida.",
                day,
                time,
                leg["variation"],
                leg["currency"],
            )
            continue

        conversions.append(
            CurrencyConversion(
                date=parse_date(day),
                time=time,
                eur_amount=eur["variation"],
                foreign_amount=foreign["variation"],
                foreign_currency=foreign["currency"],
            )
        )

    return conversions
