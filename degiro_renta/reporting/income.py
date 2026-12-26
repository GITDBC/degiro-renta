"""
Report sections for the dividends, the credit interest and the other
amounts credited to the account, and the note that asks the user to
qualify the latter.

Attributes:
    OTHER_INCOME_CATEGORY: Heading the note about the amounts credited
        is listed under.
"""

# Standard libraries
from typing import Final

# 3pps
from rich.console import Console
from rich.text import Text

# Own modules
from degiro_renta.calculation.dividends import total_dividend_income
from degiro_renta.domain.income import DividendIncome
from degiro_renta.domain.money import ZERO
from degiro_renta.domain.report import ReportData
from degiro_renta.reporting.helpers import (
    BOX_MODEL_NOTE,
    Notice,
    bold_text,
    boxes_table,
    format_date,
    format_decimal,
    new_table,
    print_section,
)

OTHER_INCOME_CATEGORY: Final[str] = "Otros importes abonados"


def _dividend_amounts(
    dividend: DividendIncome, *, with_foreign: bool
) -> list[str | Text]:
    """
    Give the amounts of one dividend in the columns of the table: the
    gross amount, the Spanish withholding, the foreign one when the
    table has that column, and the net amount.

    Args:
        dividend: Dividend collected.
        with_foreign: Whether the table has a column for the foreign
            withholdings.

    Returns:
        The formatted amounts, in the order of the columns.
    """

    domestic = dividend.withholding_eur if dividend.domestic else ZERO
    foreign = ZERO if dividend.domestic else dividend.withholding_eur
    cells: list[str | Text] = [
        format_decimal(dividend.gross_eur),
        format_decimal(domestic),
    ]

    if with_foreign:
        cells.append(format_decimal(foreign))

    cells.append(format_decimal(dividend.net_eur))

    return cells


def render_dividends(console: Console, data: ReportData) -> None:
    """
    Render the dividends collected and the tax withheld at source in
    one table whose totals are what the return asks for. Each amount
    column names its box, so the total row is what is typed.

    The Spanish withholding is a payment on account that subtracts from
    the quota (arts. 79 and 99 LIRPF) and goes into box 0597. A foreign
    one only opens the right to the double-taxation deduction (art.
    80), so it has a column of its own, shown only when there is one.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    if not data.dividends:
        print_section(console, "Dividendos cobrados")
        console.print("[dim]Sin dividendos en el ejercicio.[/dim]")
        return

    print_section(console, "Dividendos cobrados", f"Apartado B. {BOX_MODEL_NOTE}")

    with_foreign = data.foreign_withholdings > 0
    table = new_table()
    table.add_column("Fecha", no_wrap=True)
    table.add_column("ISIN")
    table.add_column("Producto", overflow="fold")
    table.add_column("Bruto\n[dim]casilla 0029[/dim]", justify="right")
    table.add_column("Retención española\n[dim]casilla 0597[/dim]", justify="right")

    if with_foreign:
        table.add_column(
            "Retención extranjera\n[dim]deducción art. 80[/dim]", justify="right"
        )

    table.add_column("Neto", justify="right")

    for dividend in data.dividends:
        table.add_row(
            format_date(dividend.date),
            dividend.isin,
            dividend.product,
            *_dividend_amounts(dividend, with_foreign=with_foreign),
        )

    gross = total_dividend_income(data.dividends)
    withheld = data.domestic_withholdings + data.foreign_withholdings
    totals = [gross, data.domestic_withholdings]

    if with_foreign:
        totals.append(data.foreign_withholdings)

    totals.append(gross - withheld)

    table.add_section()
    table.add_row(
        "",
        "",
        bold_text("TOTAL"),
        *(bold_text(format_decimal(amount)) for amount in totals),
    )

    console.print(table)

    if data.foreign_withholdings > 0:
        console.print(
            f"[yellow]{format_decimal(data.foreign_withholdings)} EUR de "
            f"retención extranjera: no es pago a cuenta, no se resta de la "
            f"cuota. Va a la deducción por doble imposición internacional "
            f"(art. 80 LIRPF), limitada al menor de la retención soportada, el "
            f"tope del convenio y el tipo medio efectivo de tu "
            f"declaración.[/yellow]"
        )


def render_interest_income(console: Console, data: ReportData) -> None:
    """
    Render the credit interest integrated into the savings base, with
    the box of the return it goes into.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    interest = data.savings_base.interest_income

    if not interest:
        return

    print_section(
        console,
        "Intereses de la cuenta",
        "Rendimientos del capital mobiliario (art. 25.2 LIRPF), integrados en "
        "la base del ahorro junto con los dividendos",
    )
    console.print(f"[dim]Apartado B. {BOX_MODEL_NOTE}[/dim]")
    console.print(
        boxes_table(
            [
                (
                    "0027",
                    "Intereses de cuentas, depósitos y activos financieros en general",
                    interest,
                )
            ]
        )
    )


def render_other_income(console: Console, data: ReportData) -> None:
    """
    Render the amounts credited that no fiscal block claims.

    Promotions and rebates depend on what the broker paid them for, so
    they are shown verbatim and left out of the base instead of being
    integrated into one they may not belong to. ``other_income_notices``
    says so under the title.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    if not data.other_income:
        return

    print_section(console, "Otros importes abonados")

    table = new_table()
    table.add_column("Fecha")
    table.add_column("Concepto", max_width=48, overflow="ellipsis")
    table.add_column("EUR", justify="right")

    for item in data.other_income:
        table.add_row(
            format_date(item.date), item.description, format_decimal(item.amount_eur)
        )

    console.print(table)


def other_income_notices(data: ReportData) -> list[Notice]:
    """
    Note that the amounts credited are left for the user to qualify.

    Promotions and rebates depend on what the broker paid them for, so
    they are shown verbatim and left out of the base.

    Args:
        data: Report data of the exercise.

    Returns:
        One notice when the exercise has such amounts, none otherwise.
    """

    if not data.other_income:
        return []

    return [
        Notice(
            message="Decide su tratamiento según lo que retribuya cada abono. Una "
            "gratificación por presentar nuevos clientes es ganancia patrimonial "
            "de la base general, y un reembolso de gastos ya pagados, un menor "
            "gasto.",
            category=OTHER_INCOME_CATEGORY,
        )
    ]
