"""
Gains and losses from exchanging foreign currency back into euros,
which the statement records as conversions with no trade attached.
"""

# Standard libraries
import logging
from collections import defaultdict, deque
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.currency import CurrencyConversion, CurrencyGain
from degiro_renta.domain.money import to_cents

_LOGGER: Final[logging.Logger] = logging.getLogger(name=__name__)


@dataclass(kw_only=True)
class _ForeignLot:
    """
    Foreign currency bought with euros, pending to be disposed of.

    Attributes:
        units: Units still held.
        cost_eur: Euro cost of those units.
    """

    units: Decimal
    cost_eur: Decimal


def calculate_currency_gains(
    conversions: tuple[CurrencyConversion, ...],
) -> tuple[CurrencyGain, ...]:
    """
    Compute the gain or loss of each disposal of foreign currency.

    Only exchanges with no trade attached are passed here. Converting
    euros into a currency acquires units at the euros paid; converting
    them back disposes of units FIFO, and the exchange difference is
    imputed at that conversion (art. 14.2.e LIRPF, DGT V0152-26). Units
    with no earlier acquisition in the statement have no determinable
    cost, so they are left out with a warning rather than given an
    invented one. The rest of the disposal keeps its gain, with the
    euros received split by units.

    Args:
        conversions: Exchanges with no trade attached, oldest first.

    Returns:
        One gain per disposal with at least one unit of known cost,
        for those units only.
    """

    lots: dict[str, deque[_ForeignLot]] = defaultdict(deque)
    gains: list[CurrencyGain] = []

    for conversion in conversions:
        currency = conversion.foreign_currency

        if conversion.eur_amount < 0 and conversion.foreign_amount > 0:
            lots[currency].append(
                _ForeignLot(
                    units=conversion.foreign_amount,
                    cost_eur=-conversion.eur_amount,
                )
            )
            continue

        if not (conversion.eur_amount > 0 and conversion.foreign_amount < 0):
            continue

        disposed = -conversion.foreign_amount
        cost, remaining = _consume_units(queue=lots[currency], units=disposed)

        if remaining > 0:
            _LOGGER.warning(
                "En el cambio de %s del %s, %s unidades no tienen coste de "
                "compra en el extracto, así que su ganancia no se calcula.",
                currency,
                conversion.date,
                remaining,
            )

        costed = disposed - remaining
        if costed == 0:
            continue

        proceeds = conversion.eur_amount * costed / disposed
        gains.append(
            CurrencyGain(
                date=conversion.date,
                currency=currency,
                units=costed,
                proceeds_eur=to_cents(value=proceeds),
                cost_eur=to_cents(value=cost),
                gain_eur=to_cents(value=proceeds - cost),
            )
        )

    return tuple(gains)


def _consume_units(
    queue: deque[_ForeignLot], units: Decimal
) -> tuple[Decimal, Decimal]:
    """
    Take units of a currency FIFO from its lots and add up their cost.

    Args:
        queue: Lots of the currency still held, oldest first. They are
            consumed in place.
        units: Units of the currency disposed of.

    Returns:
        Tuple containing:
            - Euro cost of the units taken, unrounded.
            - Units that no lot covered, zero when every unit had a
              cost.
    """

    remaining = units
    cost = ZERO

    while remaining > 0 and queue:
        lot = queue[0]
        used = min(remaining, lot.units)
        share = lot.cost_eur * used / lot.units
        cost += share
        lot.cost_eur -= share
        lot.units -= used
        remaining -= used

        if lot.units == 0:
            queue.popleft()

    return cost, remaining
