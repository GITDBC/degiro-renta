"""
Notes about the modelo 720, the return of the assets held abroad, that
the report shows under its title when the account nears the limit.
"""

# Standard libraries
from decimal import Decimal

# Own modules
from degiro_renta.constants.fiscal import (
    MODEL_720_INCREASE,
    MODEL_720_NOTICE_RATIO,
    MODEL_720_THRESHOLD,
)
from degiro_renta.constants.report import MODEL_720_CATEGORY
from degiro_renta.domain.foreign_assets import ForeignAssets
from degiro_renta.domain.report import ReportData
from degiro_renta.reporting.helpers import Notice, format_date, format_decimal


def foreign_assets_notices(data: ReportData) -> list[Notice]:
    """
    Remind of the modelo 720 when the account is near its limit.

    The tool takes Degiro as an entity abroad, so what it holds counts
    for the modelo 720 (Orden HAP/72/2013), which is filed once a block
    exceeds 50,000 EUR (arts. 42 bis and 42 ter RGGI). Securities and
    cash are separate blocks. The statement knows the cost of the
    positions, not their value on 31 December, so the note says what
    the statement shows and what decides the obligation. Whether the
    modelo was filed in an earlier year, which changes when it has to
    be filed again, is not known here, so the note says when it is.

    Args:
        data: Report data of the exercise.

    Returns:
        A note per block that is near or over the limit, none when
        both are far below it or when there is no exercise.
    """

    if data.foreign_assets is None or data.year is None:
        return []

    notices = (
        _securities_notice(assets=data.foreign_assets, year=data.year),
        _cash_notice(assets=data.foreign_assets, year=data.year),
    )

    return [notice for notice in notices if notice is not None]


def _securities_notice(assets: ForeignAssets, year: int) -> Notice | None:
    """
    Build the note about the block of securities and collective
    investment schemes.

    The modelo 720 takes the value on 31 December of the securities and
    the net asset value of the funds, ETFs included, valued as the
    Impuesto sobre el Patrimonio does (art. 42 ter.6 RGGI). Shares are
    valued at their average quotation of the last quarter or, on a
    foreign market like the Spanish ones, at their quotation on 31
    December. The statement does not carry that, so the note gives the
    cost and says what decides. Securities deposited abroad count
    whatever their issuer is (DA 18.ª LGT, art. 42 ter RGGI), unless
    the depositary is established in Spain and reports them (art. 39
    RGGI). No source read says whether Degiro is, so the note says so.

    Args:
        assets: What the account holds when the exercise closes.
        year: Exercise reported.

    Returns:
        The note, or ``None`` when the cost is far below the limit.
    """

    if not _reaches_notice(amount=assets.securities_cost):
        return None

    return Notice(
        message=f"Valores e IIC: a {format_date(value=assets.as_of)} las posiciones "
        f"abiertas cuestan {format_decimal(value=assets.securities_cost)} €. Si su "
        f"valor a 31-12 supera {format_decimal(value=MODEL_720_THRESHOLD)} €, se "
        f"declaran {_deadline(year=year)}, salvo que Degiro sea una entidad "
        f"establecida en España que informe de ellos a la "
        f"AEAT.{_repeat_condition()}",
        category=MODEL_720_CATEGORY,
        severe=assets.securities_cost > MODEL_720_THRESHOLD,
    )


def _cash_notice(assets: ForeignAssets, year: int) -> Notice | None:
    """
    Build the note about the block of accounts.

    The limit applies to the balance on 31 December and to the average
    of the last quarter, and exceeding either one is enough (art. 42
    bis.4.e RGGI). Only the balance in EUR is known, so the one in other
    currencies is not added.

    Args:
        assets: What the account holds when the exercise closes.
        year: Exercise reported.

    Returns:
        The note, or ``None`` when both balances are far below the
        limit.
    """

    average = assets.cash_average
    highest = (
        assets.cash_balance if average is None else max(assets.cash_balance, average)
    )

    if not _reaches_notice(amount=highest):
        return None

    quarter = (
        ""
        if average is None
        else f" y su media desde el 1 de octubre {format_decimal(value=average)} €"
    )

    return Notice(
        message=f"Cuenta: el saldo en euros a {format_date(value=assets.as_of)} es "
        f"{format_decimal(value=assets.cash_balance)} €{quarter}. Se declara "
        f"{_deadline(year=year)} si el saldo a 31-12 o la media del último "
        f"trimestre supera {format_decimal(value=MODEL_720_THRESHOLD)} €."
        f"{_repeat_condition()}",
        category=MODEL_720_CATEGORY,
        severe=highest > MODEL_720_THRESHOLD,
    )


def _reaches_notice(amount: Decimal) -> bool:
    """
    Tell whether an amount is close enough to the limit to be mentioned.

    Args:
        amount: Cost of the positions or cash balance.

    Returns:
        True when it reaches the share of the limit the report warns at.
    """

    return amount >= MODEL_720_THRESHOLD * MODEL_720_NOTICE_RATIO


def _deadline(year: int) -> str:
    """
    Give the period in which the modelo 720 of an exercise is filed
    (art. 7 of the Orden HAP/72/2013).

    Args:
        year: Exercise reported.

    Returns:
        The period, from 1 January to 31 March of the following year.
    """

    return f"del 1 de enero al 31 de marzo de {year + 1}"


def _repeat_condition() -> str:
    """
    Explain when the modelo 720 is filed again in a later year, which
    the statement cannot tell (arts. 42 bis.5 and 42 ter.5 RGGI).

    Returns:
        The sentence, with a leading space.
    """

    return (
        f" Si ya lo presentaste un año anterior, solo se repite si el bloque ha "
        f"aumentado más de {format_decimal(value=MODEL_720_INCREASE)} € desde la "
        f"última declaración o se ha extinguido la titularidad de algo ya declarado."
    )
