"""
Construction of the dividends collected, with their withholdings, from
the grouped statement rows.
"""

# Standard libraries
import logging
from decimal import Decimal
from typing import Final

# Own modules
from degiro_renta.constants.classification import SPANISH_ISIN_PREFIX
from degiro_renta.constants.money import EUR, ZERO
from degiro_renta.domain.income import DividendIncome
from degiro_renta.parsing.descriptions import is_dividend_row, is_withholding_row
from degiro_renta.parsing.exchanges import implied_exchange_rate
from degiro_renta.parsing.rows import AccountRow
from degiro_renta.parsing.values import parse_date

_LOGGER: Final[logging.Logger] = logging.getLogger(name=__name__)


def sum_dividend_withholding(rows: list[AccountRow], currency: str) -> Decimal:
    """
    Add up the net tax withheld at source inside a dividend group.

    A withholding is a negative row and a refund of it a positive one,
    so adding the rows with their sign leaves what was finally withheld.

    Args:
        rows: Rows of a single group, sharing an order ID or a
            ``(date, time, ISIN)`` key.
        currency: Currency the gross dividend is denominated in.

    Returns:
        Withholding as a positive amount, in that same currency.
    """

    return -sum(
        (
            row["variation"]
            for row in rows
            if is_withholding_row(description=row["description"])
            and row["currency"] == currency
        ),
        start=ZERO,
    )


def warn_on_stray_withholdings(rows: list[AccountRow], currency: str | None) -> None:
    """
    Warn about the withholding rows no dividend of the group takes in.

    A refund posted on another day than the dividend, or a withholding
    in another currency than its payment, falls here. Leaving it out of
    the figures without saying so would misstate what was withheld.

    Args:
        rows: Rows of a single group, sharing an order ID or a
            ``(date, time, ISIN)`` key.
        currency: Currency of the gross dividend of the group, or
            ``None`` when the group holds no dividend.

    Returns:
        None.
    """

    for row in rows:
        if (
            is_withholding_row(description=row["description"])
            and row["currency"] != currency
        ):
            _LOGGER.warning(
                "Retención del dividendo de %s (%s) de %s %s sin dividendo "
                "que la acompañe en el mismo cobro, así que no se ha tenido "
                "en cuenta. Si es la devolución o la corrección de otro "
                "cobro, ajústala a mano.",
                row["isin"],
                row["date"],
                row["variation"],
                row["currency"],
            )


def build_group_dividend(rows: list[AccountRow]) -> DividendIncome | None:
    """
    Build a ``DividendIncome`` from grouped rows, if any.

    A dividend payment appears as a gross row optionally followed by a
    withholding row for the tax taken at source. Both are matched by the
    ``(date, time, ISIN)`` fallback key because Degiro assigns them no
    order ID. Every gross row of the group is added up, so a payment
    split across two lines counts in full.

    A dividend paid in a foreign currency is converted with the rate
    implied by the ``Cambio de Divisa`` pair Degiro settled it with.
    Only when the statement carries no such pair is the payment
    excluded, with a warning, since there is then no rate to convert it
    by.

    Args:
        rows: Rows of a single group, sharing an order ID or a
            ``(date, time, ISIN)`` key.

    Returns:
        The dividend collected, or ``None`` when the group holds none.

    Raises:
        ValueError: If the payment date is not valid.
    """

    gross_rows = [
        row for row in rows if is_dividend_row(description=row["description"])
    ]

    warn_on_stray_withholdings(
        rows=rows, currency=gross_rows[0]["currency"] if gross_rows else None
    )

    if not gross_rows:
        return None

    header = gross_rows[0]
    currency = header["currency"]
    gross = sum((row["variation"] for row in gross_rows), start=ZERO)
    withholding = sum_dividend_withholding(rows=rows, currency=currency)
    rate = Decimal(value=1) if currency == EUR else implied_exchange_rate(rows=rows)

    if rate is None:
        _LOGGER.warning(
            "El dividendo de %s (%s) está en %s y el extracto no trae "
            "su cambio de divisa. Se excluye del informe fiscal. Añádelo "
            "a mano al tipo de cambio oficial, que es el que publica el BCE.",
            header["isin"],
            header["date"],
            currency,
        )
        return None

    return DividendIncome(
        date=parse_date(text=header["date"]),
        isin=header["isin"],
        product=header["product"],
        gross_eur=gross * rate,
        withholding_eur=withholding * rate,
        domestic=header["isin"].startswith(SPANISH_ISIN_PREFIX),
    )
