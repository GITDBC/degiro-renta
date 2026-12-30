"""
Gathering of what the account holds abroad when an exercise closes,
which the report compares with the limit of the modelo 720. Securities
are taken at their cost, since the statement does not value them.
"""

# Standard libraries
from datetime import date, timedelta
from decimal import Decimal

# Own modules
from degiro_renta.calculation.fifo import calculate_fifo
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.foreign_assets import ForeignAssets
from degiro_renta.domain.statement import AccountStatement


def balance_on(entries: tuple[tuple[date, Decimal], ...], day: date) -> Decimal:
    """
    Look up the cash balance at the end of a day.

    Among the rows of the latest date on or before ``day``, the first
    one in the statement stands for the end of that day, since the
    export lists the newest row first.

    Args:
        entries: Balances after each row, dated, in statement order.
        day: Day to look the balance up.

    Returns:
        The balance at the end of the latest day with a row on or before
        ``day``, zero when the statement has none that early.
    """

    latest: date | None = None
    balance = ZERO

    for entry_date, amount in entries:
        if entry_date <= day and (latest is None or entry_date > latest):
            latest = entry_date
            balance = amount

    return balance


def average_balance(
    entries: tuple[tuple[date, Decimal], ...], since: date, until: date
) -> Decimal:
    """
    Average the daily cash balance over a range of days.

    Args:
        entries: Balances after each row, dated, in statement order.
        since: First day of the range.
        until: Last day of the range, included.

    Returns:
        The mean of the end-of-day balances of every day of the range.
    """

    days = (until - since).days + 1

    total = sum(
        (
            balance_on(entries=entries, day=since + timedelta(days=offset))
            for offset in range(days)
        ),
        start=ZERO,
    )

    return total / days


def build_foreign_assets(statement: AccountStatement, year: int) -> ForeignAssets:
    """
    Gather what the account holds abroad when an exercise closes.

    The cost leaves out the ISINs the statement could not value in
    euros, which are not in its operations either.

    Args:
        statement: Parsed Degiro account statement.
        year: Exercise whose closing position is wanted.

    Returns:
        The cost of the open positions and the cash balance on 31
        December, or on the last day the statement covers when that
        comes first, and the average cash balance from 1 October to
        that day, ``None`` when that day is before 1 October.
    """

    year_end = date(year=year, month=12, day=31)
    as_of = (
        year_end if statement.last_date is None else min(year_end, statement.last_date)
    )

    _, lots = calculate_fifo(
        operations=[
            operation for operation in statement.operations if operation.date <= as_of
        ]
    )
    cost = sum(
        (lot.quantity * lot.unit_cost for queue in lots.values() for lot in queue),
        start=ZERO,
    )

    quarter_start = date(year=year, month=10, day=1)
    average = (
        average_balance(
            entries=statement.cash_balances, since=quarter_start, until=as_of
        )
        if as_of >= quarter_start
        else None
    )

    return ForeignAssets(
        as_of=as_of,
        securities_cost=cost,
        cash_balance=balance_on(entries=statement.cash_balances, day=as_of),
        cash_average=average,
    )
