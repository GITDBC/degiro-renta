"""
Report sections for the sales of the exercise and the transmissions of
financial assets. The sales are shown as the entries of the section F2
of the return, each with its boxes and the return of the sales it adds
up, which is all the return needs.

The box numbers are those of ``BOX_MODEL_YEAR``, in
``constants.tax_return``.
"""

# Standard libraries
from collections.abc import Sequence
from decimal import Decimal

# 3pps
from rich.console import Console
from rich.table import Table
from rich.text import Text

# Own modules
from degiro_renta.calculation.declaration import ReturnEntry, build_return_entries
from degiro_renta.constants.money import ZERO
from degiro_renta.constants.report import TRANSMISSION_STYLE
from degiro_renta.constants.tax_return import (
    BLOCK_BOXES,
    BOX_MODEL_NOTE,
    BOX_MODEL_SOURCE,
    DEBT_INCOME_BOX,
)
from degiro_renta.domain.operations import Sale
from degiro_renta.domain.report import ReportData
from degiro_renta.domain.tax_return import BlockBoxes, ReturnBlock
from degiro_renta.reporting.helpers import (
    bold_text,
    boxes_table,
    format_date,
    format_decimal,
    new_table,
    print_section,
    signed_amount,
)


def render_sales(console: Console, data: ReportData) -> None:
    """
    Render the sales of the exercise as the entries of the return, each
    with its boxes and its percentage of gain or loss. Values are
    the broker's real euros with the fees already inside both of them
    (art. 35 LIRPF), so they must not be deducted again.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    if not data.sales:
        print_section(console=console, title="Ventas del ejercicio")
        console.print("[dim]Sin ventas en el ejercicio.[/dim]")
        return

    _print_return_entries(
        console=console,
        entries=build_return_entries(
            sales=data.sales, deferrals=data.wash_sale.deferrals
        ),
    )


def render_debt_sales(console: Console, data: ReportData) -> None:
    """
    Render the transmissions of financial assets of art. 25.2.b LIRPF.

    Their result is capital income, not a capital gain, so the return
    declares them in the section B, in ``DEBT_INCOME_BOX``, and they
    integrate into the capital-income block of the savings base. The
    box takes the capital income of the exercise from those assets.

    Args:
        console: Rich console the report is printed to.
        data: Report data of the exercise.

    Returns:
        None.
    """

    if not data.debt_sales:
        return

    print_section(
        console=console,
        title="Transmisión de activos financieros (art. 25.2.b LIRPF)",
        caption="Rendimiento del capital mobiliario: va con dividendos e intereses, "
        "no con las ganancias y pérdidas patrimoniales",
    )
    _print_fifo_detail(
        console=console, sales=data.debt_sales, result_header="Rendimiento"
    )
    console.print(f"[dim]Apartado B. {BOX_MODEL_NOTE}[/dim]")
    console.print(boxes_table(rows=[(*DEBT_INCOME_BOX, data.savings_base.debt_income)]))
    console.print()


def _print_return_entries(console: Console, entries: Sequence[ReturnEntry]) -> None:
    """
    Print the entries of the return block by block, each block in a
    section of its own that names what it holds, its boxes and the
    model they come from, closed by its totals.

    Args:
        console: Rich console the report is printed to.
        entries: Entries of the return, grouped by block.

    Returns:
        None.
    """

    for block in ReturnBlock:
        in_block = [entry for entry in entries if entry.block is block]
        if not in_block:
            continue

        boxes = BLOCK_BOXES[block]
        print_section(
            console=console,
            title=f"Ventas del ejercicio · {boxes.kind}",
            caption=f"{boxes.title}. Apartado F2, casillas {boxes.span} del "
            f"{BOX_MODEL_SOURCE}.",
        )

        for entry in in_block:
            console.print(_entry_table(entry=entry, boxes=boxes))
            console.print()

        console.print(_totals_table(entries=in_block, boxes=boxes))


def _print_fifo_detail(
    console: Console, sales: Sequence[Sale], result_header: str
) -> None:
    """
    Print the FIFO detail of the sales, one table per ISIN.

    Args:
        console: Rich console the report is printed to.
        sales: Sales matched by FIFO, in chronological order.
        result_header: Header of the column that holds the result.

    Returns:
        None.
    """

    by_isin: dict[str, list[Sale]] = {}
    for sale in sales:
        by_isin.setdefault(sale.isin, []).append(sale)

    for isin, isin_sales in by_isin.items():
        title = f"{isin_sales[0].product} ({isin})"
        console.print(
            _fifo_table(sales=isin_sales, result_header=result_header, title=title)
        )
        console.print()


def _entry_table(entry: ReturnEntry, boxes: BlockBoxes) -> Table:
    """
    Build the table of one entry of the return, with the box, the label
    and the value of each field to fill in.

    Args:
        entry: Entry of the return.
        boxes: Boxes of the block of the entry.

    Returns:
        The table, titled with the name and the ISIN.
    """

    count = len(entry.sales)
    sales = "1 venta" if count == 1 else f"{count} ventas"
    table = new_table()
    table.title = f"{entry.name} ({entry.isin}) · {sales}"
    table.add_column(header="Casilla", no_wrap=True)
    table.add_column(header="Concepto", no_wrap=True)
    table.add_column(header="Valor", justify="right", overflow="fold")

    if boxes.fund_id is not None:
        table.add_row(
            *boxes.fund_id, Text(text="No figura en el extracto", style="dim")
        )

    if boxes.name is not None:
        table.add_row(*boxes.name, entry.name)

    table.add_row(*boxes.transfer, format_decimal(value=entry.transfer_value))
    table.add_row(*boxes.acquisition, format_decimal(value=entry.acquisition_cost))

    if entry.result >= 0:
        table.add_row(*boxes.gain, signed_amount(value=entry.result, bold=True))
    else:
        table.add_row(*boxes.loss, signed_amount(value=entry.result, bold=True))
        table.add_row(
            *boxes.computable, signed_amount(value=entry.computable_loss, bold=True)
        )

    if entry.repurchased:
        table.add_row("", "Recompra de valores homogéneos", bold_text(text="Marcar"))

    table.add_section()
    table.add_row(
        "",
        Text(text="Rentabilidad (no se declara)", style="dim"),
        _percentage(value=entry.result_pct),
    )

    return table


def _totals_table(entries: Sequence[ReturnEntry], boxes: BlockBoxes) -> Table:
    """
    Build the table with the boxes that add up a block.

    Args:
        entries: Entries of the block.
        boxes: Boxes of the block.

    Returns:
        The table with the sum of the gains and the sum of the losses.
    """

    gains = sum((entry.result for entry in entries if entry.result > 0), start=ZERO)
    losses = sum((entry.computable_loss for entry in entries), start=ZERO)

    table = new_table()
    table.title = f"Totales · {boxes.kind}"
    table.add_column(header="Casilla", no_wrap=True)
    table.add_column(header="Concepto")
    table.add_column(header="Importe", justify="right")
    table.add_row(*boxes.gains_total, signed_amount(value=gains, bold=True))
    table.add_row(*boxes.losses_total, signed_amount(value=losses, bold=True))

    return table


def _fifo_table(sales: Sequence[Sale], result_header: str, title: str) -> Table:
    """
    Build the FIFO detail of some sales, with the acquisition lines of
    each one and its transmission.

    Args:
        sales: Sales matched by FIFO, in chronological order.
        result_header: Header of the column that holds the result.
        title: Title of the table.

    Returns:
        The table.
    """

    table = new_table()
    table.title = title
    table.add_column(header="Adquis.", no_wrap=True)
    table.add_column(header="Transm.", no_wrap=True)
    table.add_column(header="Cant.", justify="right")
    table.add_column(header="Valor adq.", justify="right")
    table.add_column(header="Valor transm.", justify="right")
    table.add_column(header=result_header, justify="right")
    table.add_column(header="%", justify="right")

    for index, sale in enumerate(iterable=sales):
        if index:
            table.add_section()
        _add_sale_rows(table=table, sale=sale)

    return table


def _percentage(value: Decimal | None, *, bold: bool = False) -> Text | str:
    """
    Format a gain or loss percentage, colored by its sign.

    Args:
        value: Percentage, or ``None`` when it cannot be measured.
        bold: Whether to add bold to the color.

    Returns:
        The colored percentage, or an empty cell when there is none.
    """

    if value is None:
        return ""

    return signed_amount(value=value, bold=bold, suffix=" %")


def _add_sale_rows(table: Table, sale: Sale) -> None:
    """
    Add a sale to the FIFO detail, with one row per acquisition date.

    Columns follow the chronology: acquisition first, transmission
    after, then the result. A sale whose lots share one acquisition
    date fits in one row. One that consumed lots bought on different
    days lists a row per acquisition date and closes with a row, on a
    background, for the transmission as a whole.

    Args:
        table: Table being filled.
        sale: Sale matched by FIFO.

    Returns:
        None.
    """

    transmission: list[str | Text] = [
        format_date(value=sale.date),
        str(object=sale.quantity),
        format_decimal(value=sale.acquisition_cost),
        format_decimal(value=sale.transfer_value),
        signed_amount(value=sale.gain_loss, bold=True),
        _percentage(value=sale.gain_loss_pct, bold=True),
    ]

    if len(sale.matches) <= 1:
        acquired = (
            format_date(value=sale.matches[0].acquisition_date) if sale.matches else ""
        )
        table.add_row(acquired, *transmission, style=TRANSMISSION_STYLE)
        return

    for match in sale.matches:
        table.add_row(
            format_date(value=match.acquisition_date),
            "",
            str(object=match.quantity),
            format_decimal(value=match.acquisition_cost),
            format_decimal(value=match.transfer_value),
            signed_amount(value=match.gain_loss),
            "",
        )

    table.add_row("", *transmission, style=TRANSMISSION_STYLE)
