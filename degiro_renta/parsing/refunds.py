"""
Refunds of transaction costs and of the fees and taxes of an instrument,
subtracted from the charges they repay instead of being reported as
income.
"""

# Standard libraries
import logging
from datetime import date
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta.constants.money import EUR, ZERO
from degiro_renta.domain.income import OtherIncome
from degiro_renta.domain.statement import StatementRowKind
from degiro_renta.parsing.descriptions import (
    classify_description,
    is_transaction_cost_row,
)
from degiro_renta.parsing.rows import AccountRow, GroupKey
from degiro_renta.parsing.values import parse_date

_LOGGER: Final[logging.Logger] = logging.getLogger(name=__name__)


def apply_fee_refunds(
    groups: dict[GroupKey, list[AccountRow]],
    refunds: list[tuple[date, Decimal, str]],
) -> list[OtherIncome]:
    """
    Subtract the refunds of transaction costs from the costs they repay.

    A refund of what was paid is not an income, because the expense was
    smaller (art. 35.1.b and 35.2 LIRPF, which count only what the buyer
    or the seller paid). Degiro's promotion repays the first transaction
    costs of the account, so each refund takes the oldest costs charged
    up to its date that it has not repaid yet, and the rows are
    corrected in place before the operations are built from them.

    Args:
        groups: Rows of the statement grouped per order.
        refunds: Refunds credited, as date, amount and description.

    Returns:
        What no cost was left to repay, as other income to be reviewed.

    Raises:
        ValueError: If a date in the sheet is not valid.
    """

    costs = sorted(
        (
            row
            for rows in groups.values()
            for row in rows
            if is_transaction_cost_row(description=row["description"])
            and row["currency"] == EUR
        ),
        key=lambda row: (parse_date(text=row["date"]), row["time"]),
    )
    unrepaid: list[OtherIncome] = []

    for day, amount, description in sorted(refunds, key=lambda refund: refund[0]):
        remaining, repaid = _repay(costs=costs, day=day, amount=amount)
        _warn_on_refund(
            description=description,
            day=day,
            amount=amount,
            subtracted=amount - remaining,
            repaid=repaid,
        )

        if remaining > ZERO:
            unrepaid.append(
                OtherIncome(date=day, description=description, amount_eur=remaining)
            )

    return unrepaid


def apply_charge_refunds(groups: dict[GroupKey, list[AccountRow]]) -> None:
    """
    Subtract the refunds of the fees and taxes of an instrument from the
    charges they pay back, and remove their groups. A fee or tax that is
    refunded was not finally paid, so it is not part of the acquisition
    value or a cost of the transmission (art. 35.1.b and 35.2 LIRPF,
    which count what the buyer or the seller paid). The charge rows are
    corrected in place before the operations are built from them.

    Args:
        groups: Rows of the statement grouped per order. The refund
            groups are removed from it.

    Returns:
        None.

    Raises:
        ValueError: If a date in the sheet is not valid.
    """

    refund_keys = [
        key
        for key, rows in groups.items()
        if _is_charge_refund_group(key=key, rows=rows)
    ]

    for key in refund_keys:
        for refund in groups.pop(key):
            charge = _charge_to_repay(groups=groups, refund=refund)

            if charge is not None:
                charge["variation"] += refund["variation"]

            _warn_on_charge_refund(refund=refund, repaid=charge is not None)


def _repay(costs: list[AccountRow], day: date, amount: Decimal) -> tuple[Decimal, int]:
    """
    Repay one refund against the oldest costs charged up to its date.

    Args:
        costs: Transaction-cost rows, oldest first. They are corrected
            in place.
        day: Date the refund was credited.
        amount: Amount of the refund.

    Returns:
        What was left over and the number of cost rows that were
        repaid.

    Raises:
        ValueError: If the date of a row is not valid.
    """

    remaining = amount
    repaid = 0

    for row in costs:
        if remaining <= ZERO or parse_date(text=row["date"]) > day:
            break

        charged = -row["variation"]
        if charged <= ZERO:
            continue

        take = min(charged, remaining)
        row["variation"] += take
        remaining -= take
        repaid += 1

    return remaining, repaid


def _warn_on_refund(
    description: str, day: date, amount: Decimal, subtracted: Decimal, repaid: int
) -> None:
    """
    Warn about what a refund subtracted from the costs, and about the
    part left over, so the user can undo the adjustment.

    Args:
        description: Description of the refund row.
        day: Date the refund was credited.
        amount: Amount of the refund.
        subtracted: Part of the refund subtracted from the costs.
        repaid: Number of cost rows the refund repaid.

    Returns:
        None.
    """

    credited = day.strftime(format="%d-%m-%Y")
    left = amount - subtracted

    if subtracted <= ZERO:
        _LOGGER.warning(
            "El abono «%s» de %s EUR (%s) no tiene costes de transacción "
            "anteriores que repagar, así que se muestra en otros importes "
            "abonados.",
            description,
            amount,
            credited,
        )
        return

    _LOGGER.warning(
        "Del abono «%s» de %s EUR (%s) se han restado %s EUR de los costes "
        "de transacción más antiguos que repaga (%d cargo(s)), porque "
        "devuelve gastos ya pagados (arts. 35.1.b y 35.2 LIRPF) y no es un "
        "ingreso. Si Degiro lo califica de otro modo, deshaz el ajuste.",
        description,
        amount,
        credited,
        subtracted,
        repaid,
    )

    if left > ZERO:
        _LOGGER.warning(
            "Los %s EUR restantes del abono «%s» no tienen costes que "
            "repagar, así que se muestran en otros importes abonados.",
            left,
            description,
        )


def _is_charge_refund_group(key: GroupKey, rows: list[AccountRow]) -> bool:
    """
    Tell whether a group only holds refunds of charges of an instrument.

    Degiro credits back a fee or a tax of an ISIN as a positive row with
    the description of the charge and no order ID, for example the
    Spanish Transaction Tax that Degiro credits back the day after a
    purchase sold the same day. Such a row has no order to join, so it
    makes a group of its own.

    Args:
        key: Grouping key of the rows.
        rows: Rows of the group.

    Returns:
        ``True`` when the group has no order ID and every row is a
        positive fee or tax of the instrument.
    """

    return isinstance(key, tuple) and all(
        classify_description(description=row["description"]) is StatementRowKind.FEE
        and row["variation"] > ZERO
        for row in rows
    )


def _charge_to_repay(
    groups: dict[GroupKey, list[AccountRow]], refund: AccountRow
) -> AccountRow | None:
    """
    Find the charge a refund of an instrument pays back, which is the
    latest charge up to its date with the same description, ISIN,
    currency and amount. A refund is matched to one charge returned in
    full, since that is the only case the statement shows.

    Args:
        groups: Rows of the statement grouped per order.
        refund: Positive row that refunds a charge.

    Returns:
        The charge, or ``None`` when no charge matches the refund.

    Raises:
        ValueError: If the date of a row is not valid.
    """

    day = parse_date(text=refund["date"])
    charges = [
        row
        for rows in groups.values()
        for row in rows
        if row["isin"] == refund["isin"]
        and row["description"] == refund["description"]
        and row["currency"] == refund["currency"]
        and -row["variation"] == refund["variation"]
        and parse_date(text=row["date"]) <= day
    ]

    return max(
        charges,
        key=lambda row: (parse_date(text=row["date"]), row["time"]),
        default=None,
    )


def _warn_on_charge_refund(refund: AccountRow, *, repaid: bool) -> None:
    """
    Warn about a refund of a charge of an instrument, whether it was
    subtracted from its charge or left out for want of one, so the user
    can check the adjustment.

    Args:
        refund: Positive row that refunds a charge.
        repaid: Whether a charge of the same amount was found and
            corrected.

    Returns:
        None.
    """

    if repaid:
        _LOGGER.warning(
            "La devolución «%s» de %s %s en %s (%s) se ha restado del cargo "
            "que devuelve, porque ese gasto no se llegó a pagar (arts. "
            "35.1.b y 35.2 LIRPF).",
            refund["description"],
            refund["variation"],
            refund["currency"],
            refund["isin"],
            refund["date"],
        )
        return

    _LOGGER.warning(
        "La devolución «%s» de %s %s en %s (%s) no tiene un cargo anterior "
        "del mismo importe que devolver y queda fuera del informe. Revísala "
        "a mano.",
        refund["description"],
        refund["variation"],
        refund["currency"],
        refund["isin"],
        refund["date"],
    )
