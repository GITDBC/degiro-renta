"""
Report sections for the gains and losses of currency exchanges and for
the trades left out for having no euro consideration.
"""

# 3pps
from rich.console import Console

# Own modules
from degiro_renta.domain.report import ReportData
from degiro_renta.reporting.helpers import (
    format_date,
    format_decimal,
    new_table,
    print_section,
    signed_amount,
)


def render_currency_gains(console: Console, data: ReportData) -> None:
    """
    Render the gains and losses of currency exchanges with no trade.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    if not data.currency_gains:
        return

    print_section(
        console=console,
        title="Ganancias y pérdidas por cambio de divisa",
        caption="FIFO por divisa sobre los cambios sin operación asociada, "
        "imputados al convertir (arts. 33.1 y 14.2.e LIRPF)",
    )

    table = new_table()
    table.add_column(header="Fecha")
    table.add_column(header="Divisa")
    table.add_column(header="Unidades", justify="right")
    table.add_column(header="Transmitido EUR", justify="right")
    table.add_column(header="Coste EUR", justify="right")
    table.add_column(header="G/P", justify="right")

    for gain in data.currency_gains:
        table.add_row(
            format_date(value=gain.date),
            gain.currency,
            format_decimal(value=gain.units),
            format_decimal(value=gain.proceeds_eur),
            format_decimal(value=gain.cost_eur),
            signed_amount(value=gain.gain_eur),
        )

    console.print(table)


def render_unvalued_operations(console: Console, data: ReportData) -> None:
    """
    Render the trades left out for having no euro consideration.

    How to compute them apart is said in the notice under the title.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    if not data.unvalued_operations:
        return

    print_section(
        console=console,
        title="Operaciones excluidas por no tener contravalor en EUR",
        caption="El extracto no trae el cambio de divisa de estas órdenes",
    )

    table = new_table()
    table.add_column(header="Fecha")
    table.add_column(header="ISIN")
    table.add_column(header="Concepto", max_width=44, overflow="ellipsis")
    table.add_column(header="Importe", justify="right")
    table.add_column(header="Divisa")

    for operation in data.unvalued_operations:
        table.add_row(
            format_date(value=operation.date),
            operation.isin,
            operation.description,
            format_decimal(value=operation.amount),
            operation.currency,
        )

    console.print(table)
