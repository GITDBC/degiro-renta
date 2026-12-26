"""
Report sections for the sales of the exercise and the transmissions of
financial assets. The sales are shown as the entries of the section F2
of the return, each with its boxes and the return of the sales it adds
up, which is all the return needs.

The box numbers are those of ``BOX_MODEL_YEAR``.

Attributes:
    TRANSMISSION_STYLE: Style of the row that stands for the
        transmission of a sale. It is a bold background, so the text
        keeps its colors.
    BLOCK_BOXES: Boxes of each block of the section F2 in that model.
    DEBT_INCOME_BOX: Box of the section B in that model, and its label,
        that adds up the results of the financial assets transmitted.
"""

# Standard libraries
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

# 3pps
from rich.console import Console
from rich.table import Table
from rich.text import Text

# Own modules
from degiro_renta.calculation.declaration import (
    ReturnBlock,
    ReturnEntry,
    build_return_entries,
)
from degiro_renta.domain.money import ZERO
from degiro_renta.domain.operations import Sale
from degiro_renta.domain.report import ReportData
from degiro_renta.reporting.helpers import (
    BOX_MODEL_NOTE,
    BOX_MODEL_SOURCE,
    bold_text,
    boxes_table,
    format_date,
    format_decimal,
    new_table,
    print_section,
    signed_amount,
)

TRANSMISSION_STYLE: Final[str] = "bold on grey23"


@dataclass(frozen=True, kw_only=True)
class _BlockBoxes:
    """
    Boxes of one block of the section F2, each as its number and its
    label in the model.

    Attributes:
        kind: Short name of what the block holds, shown in the heading
            of its section.
        title: Name of the block in the model.
        span: First and last box of the block.
        fund_id: Box of the tax ID of the fund, or ``None`` when the
            block has none.
        name: Box of the name of the issuer or of the securities, or
            ``None`` when the block has none.
        transfer: Box of the global amount of the transmissions.
        acquisition: Box of the global acquisition value.
        gain: Box of the gain.
        loss: Box of the loss obtained.
        computable: Box of the loss that integrates in the exercise.
        gains_total: Box that adds up the gains of the block.
        losses_total: Box that adds up the losses of the block.
    """

    kind: str
    title: str
    span: str
    fund_id: tuple[str, str] | None
    name: tuple[str, str] | None
    transfer: tuple[str, str]
    acquisition: tuple[str, str]
    gain: tuple[str, str]
    loss: tuple[str, str]
    computable: tuple[str, str]
    gains_total: tuple[str, str]
    losses_total: tuple[str, str]


BLOCK_BOXES: Final[dict[ReturnBlock, _BlockBoxes]] = {
    ReturnBlock.SHARES: _BlockBoxes(
        kind="Acciones",
        title="Acciones admitidas a negociación",
        span="0326 a 0340",
        fund_id=None,
        name=("0327", "Entidad emisora"),
        transfer=("0328", "Importe global de las transmisiones"),
        acquisition=("0331", "Valor de adquisición global"),
        gain=("0332", "Ganancias patrimoniales"),
        loss=("0337", "Pérdidas patrimoniales. Importe obtenido"),
        computable=("0338", "Pérdidas patrimoniales. Importe computable"),
        gains_total=("0339", "Suma de ganancias patrimoniales"),
        losses_total=("0340", "Suma de pérdidas patrimoniales"),
    ),
    ReturnBlock.LISTED_FUNDS: _BlockBoxes(
        kind="ETF",
        title="Fondos cotizados (ETF) e IIC extranjeras análogas",
        span="2224 a 2236",
        fund_id=("2225", "NIF de la sociedad o fondo"),
        name=("2226", "Denominación de los valores"),
        transfer=("2227", "Importe global de las transmisiones"),
        acquisition=("2229", "Importe global de las adquisiciones"),
        gain=("2230", "Ganancias patrimoniales"),
        loss=("2233", "Pérdidas patrimoniales"),
        computable=("2234", "Pérdidas patrimoniales imputables"),
        gains_total=("2235", "Suma de ganancias patrimoniales"),
        losses_total=("2236", "Suma de pérdidas patrimoniales"),
    ),
    ReturnBlock.SOCIMI: _BlockBoxes(
        kind="SOCIMI",
        title="SOCIMI",
        span="0310 a 0325",
        fund_id=("0311", "NIF de la sociedad"),
        name=None,
        transfer=("0312", "Importe global de las transmisiones"),
        acquisition=("0315", "Importe global de las adquisiciones"),
        gain=("0316", "Ganancias patrimoniales"),
        loss=("0321", "Pérdidas patrimoniales"),
        computable=("0322", "Pérdidas patrimoniales imputables"),
        gains_total=("0324", "Suma de ganancias patrimoniales"),
        losses_total=("0325", "Suma de pérdidas patrimoniales"),
    ),
}

DEBT_INCOME_BOX: Final[tuple[str, str]] = (
    "0031",
    "Rendimientos procedentes de la transmisión, amortización o reembolso de "
    "otros activos financieros",
)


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

    return signed_amount(value, bold=bold, suffix=" %")


def _entry_table(entry: ReturnEntry, boxes: _BlockBoxes) -> Table:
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
    table.add_column("Casilla", no_wrap=True)
    table.add_column("Concepto", no_wrap=True)
    table.add_column("Valor", justify="right", overflow="fold")

    if boxes.fund_id is not None:
        table.add_row(*boxes.fund_id, Text("No figura en el extracto", style="dim"))

    if boxes.name is not None:
        table.add_row(*boxes.name, entry.name)

    table.add_row(*boxes.transfer, format_decimal(entry.transfer_value))
    table.add_row(*boxes.acquisition, format_decimal(entry.acquisition_cost))

    if entry.result >= 0:
        table.add_row(*boxes.gain, signed_amount(entry.result, bold=True))
    else:
        table.add_row(*boxes.loss, signed_amount(entry.result, bold=True))
        table.add_row(
            *boxes.computable, signed_amount(entry.computable_loss, bold=True)
        )

    if entry.repurchased:
        table.add_row("", "Recompra de valores homogéneos", bold_text("Marcar"))

    table.add_section()
    table.add_row(
        "",
        Text("Rentabilidad (no se declara)", style="dim"),
        _percentage(entry.result_pct),
    )

    return table


def _totals_table(entries: Sequence[ReturnEntry], boxes: _BlockBoxes) -> Table:
    """
    Build the table with the boxes that add up a block.

    Args:
        entries: Entries of the block.
        boxes: Boxes of the block.

    Returns:
        The table with the sum of the gains and the sum of the losses.
    """

    gains = sum((entry.result for entry in entries if entry.result > 0), ZERO)
    losses = sum((entry.computable_loss for entry in entries), ZERO)

    table = new_table()
    table.title = f"Totales · {boxes.kind}"
    table.add_column("Casilla", no_wrap=True)
    table.add_column("Concepto")
    table.add_column("Importe", justify="right")
    table.add_row(*boxes.gains_total, signed_amount(gains, bold=True))
    table.add_row(*boxes.losses_total, signed_amount(losses, bold=True))

    return table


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
            console,
            f"Ventas del ejercicio · {boxes.kind}",
            f"{boxes.title}. Apartado F2, casillas {boxes.span} del "
            f"{BOX_MODEL_SOURCE}.",
        )

        for entry in in_block:
            console.print(_entry_table(entry, boxes))
            console.print()

        console.print(_totals_table(in_block, boxes))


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
        format_date(sale.date),
        str(sale.quantity),
        format_decimal(sale.acquisition_cost),
        format_decimal(sale.transfer_value),
        signed_amount(sale.gain_loss, bold=True),
        _percentage(sale.gain_loss_pct, bold=True),
    ]

    if len(sale.matches) <= 1:
        acquired = format_date(sale.matches[0].acquisition_date) if sale.matches else ""
        table.add_row(acquired, *transmission, style=TRANSMISSION_STYLE)
        return

    for match in sale.matches:
        table.add_row(
            format_date(match.acquisition_date),
            "",
            str(match.quantity),
            format_decimal(match.acquisition_cost),
            format_decimal(match.transfer_value),
            signed_amount(match.gain_loss),
            "",
        )

    table.add_row("", *transmission, style=TRANSMISSION_STYLE)


def _fifo_table(
    sales: Sequence[Sale], result_header: str, title: str | None = None
) -> Table:
    """
    Build the FIFO detail of some sales, with the acquisition lines of
    each one and its transmission.

    Args:
        sales: Sales matched by FIFO, in chronological order.
        result_header: Header of the column that holds the result.
        title: Title of the table, or ``None`` for none.

    Returns:
        The table.
    """

    table = new_table()
    table.title = title
    table.add_column("Adquis.", no_wrap=True)
    table.add_column("Transm.", no_wrap=True)
    table.add_column("Cant.", justify="right")
    table.add_column("Valor adq.", justify="right")
    table.add_column("Valor transm.", justify="right")
    table.add_column(result_header, justify="right")
    table.add_column("%", justify="right")

    for index, sale in enumerate(sales):
        if index:
            table.add_section()
        _add_sale_rows(table, sale)

    return table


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
        console.print(_fifo_table(isin_sales, result_header, title))
        console.print()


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
        print_section(console, "Ventas del ejercicio")
        console.print("[dim]Sin ventas en el ejercicio.[/dim]")
        return

    _print_return_entries(
        console, build_return_entries(data.sales, data.wash_sale.deferrals)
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
        console,
        "Transmisión de activos financieros (art. 25.2.b LIRPF)",
        "Rendimiento del capital mobiliario: va con dividendos e intereses, "
        "no con las ganancias y pérdidas patrimoniales",
    )
    _print_fifo_detail(console, data.debt_sales, "Rendimiento")
    console.print(f"[dim]Apartado B. {BOX_MODEL_NOTE}[/dim]")
    console.print(boxes_table([(*DEBT_INCOME_BOX, data.savings_base.debt_income)]))
    console.print()
