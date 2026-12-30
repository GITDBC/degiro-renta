"""
Shared builders of the test suite: account-statement rows and XLSX
files, domain objects, a captured console and a reader of the report
tables.

Attributes:
    ACCOUNT_HEADER: Header of the Degiro ``Estado de cuenta`` sheet. The
        two unlabeled columns (amount and balance) are written as empty
        cells, exactly as the real export does.
"""

# Standard libraries
import io
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Final

# 3pps
from openpyxl import Workbook
from rich.console import Console

# Own modules
from degiro_renta import (
    build_report_data,
    calculate_fifo,
    parse_account_xlsx,
    print_report,
)
from degiro_renta.calculation.wash_sale import detect_wash_sales
from degiro_renta.domain.currency import CurrencyConversion
from degiro_renta.domain.income import DividendIncome, OtherIncome
from degiro_renta.domain.operations import (
    Operation,
    OperationType,
    Sale,
    UnvaluedOperation,
)
from degiro_renta.domain.report import ReportData
from degiro_renta.domain.statement import AccountStatement
from degiro_renta.domain.wash_sale import WashSaleResult

ACCOUNT_HEADER: Final[list[str | None]] = [
    "Fecha",
    "Hora",
    "Fecha valor",
    "Producto",
    "ISIN",
    "Descripción",
    "Tipo",
    "Variación",
    None,
    "Saldo",
    None,
    "ID Orden",
]


def account_row(  # noqa: PLR0913 - test row builder
    description: str,
    *,
    currency: str | None = None,
    amount: float | str | None = None,
    isin: str | None = None,
    order_id: str | None = None,
    date_str: str = "01-02-2026",
    time: str = "10:00",
    product: str = "PROD",
) -> list[object]:
    """
    Build a single Degiro account-statement row of twelve columns. The
    amount goes to the unlabeled column 8 unchanged, so a number is
    stored as a native number, as in the real XLSX export, and text is
    stored as text.

    Args:
        description: Description of the account-statement row
            (column 5).
        currency: Variation currency code (column 7).
        amount: Variation amount (column 8), written to the cell
            unchanged.
        isin: ISIN identifier (column 4).
        order_id: Order ID (column 11).
        date_str: Operation date in ``dd-mm-yyyy`` format.
        time: Time in ``HH:MM`` format.
        product: Product name (column 3).

    Returns:
        Twelve cell values ready to append to a worksheet.
    """

    return [
        date_str,
        time,
        date_str,
        product,
        isin,
        description,
        None,
        currency,
        amount,
        currency,
        0.0,
        order_id,
    ]


def write_account_xlsx(path: Path, rows: list[list[object]]) -> Path:
    """
    Write a Degiro Account.xlsx fixture with the given data rows.

    Args:
        path: Destination path for the workbook.
        rows: Data rows, each with twelve cell values.

    Returns:
        The path to the written workbook.
    """

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Estado de cuenta"
    sheet.append(iterable=ACCOUNT_HEADER)
    for row in rows:
        sheet.append(iterable=row)

    workbook.save(filename=path)

    return path


def parse_rows(tmp_path: Path, rows: list[list[object]]) -> AccountStatement:
    """
    Write the rows to a statement and parse it.

    Args:
        tmp_path: Temporary directory unique to the test.
        rows: Data rows, each with twelve cell values.

    Returns:
        The parsed statement.
    """

    return parse_account_xlsx(
        path=write_account_xlsx(path=tmp_path / "Account.xlsx", rows=rows)
    )


def make_statement(  # noqa: PLR0913 - test builder
    *,
    operations: list[Operation] | None = None,
    dividends: list[DividendIncome] | None = None,
    connectivity_fees: Decimal = Decimal(value=0),
    interest_income: Decimal = Decimal(value=0),
    interest_expense: Decimal = Decimal(value=0),
    other_income: tuple[OtherIncome, ...] = (),
    currency_conversions: tuple[CurrencyConversion, ...] = (),
    unvalued_operations: tuple[UnvaluedOperation, ...] = (),
    last_date: date | None = None,
) -> AccountStatement:
    """
    Build an ``AccountStatement`` with only the parts a test cares
    about.

    Args:
        operations: Normalized operations of the statement.
        dividends: Dividends collected during the period.
        connectivity_fees: Absolute total of connectivity fees.
        interest_income: Credit interest collected.
        interest_expense: Debit interest charged.
        other_income: Promotions and rebates credited.
        currency_conversions: Exchanges with no trade attached.
        unvalued_operations: Trades with no euro consideration.
        last_date: Date of the most recent row of the statement, or
            ``None`` when the statement has no rows.

    Returns:
        The statement, with every unspecified concept left empty.
    """

    # The totals are dated on 2026-06-30, the exercise the synthetic
    # sales of the tests belong to.
    dated = date(year=2026, month=6, day=30)

    return AccountStatement(
        operations=tuple(operations) if operations is not None else (),
        dividends=tuple(dividends) if dividends is not None else (),
        other_income=other_income,
        currency_conversions=currency_conversions,
        unvalued_operations=unvalued_operations,
        connectivity_entries=((dated, connectivity_fees),) if connectivity_fees else (),
        interest_entries=(((dated, interest_income),) if interest_income else ())
        + (((dated, -interest_expense),) if interest_expense else ()),
        last_date=last_date,
    )


def make_operation(  # noqa: PLR0913 - test builder
    day: date,
    operation_type: OperationType,
    quantity: int,
    amount: str,
    *,
    isin: str = "ES0000000001",
    fee: str = "0",
    product: str = "TEST",
) -> Operation:
    """
    Build an ``Operation`` on any date, with ``Decimal`` money.

    Args:
        day: Date of the operation.
        operation_type: Buy or sell.
        quantity: Units bought or sold.
        amount: Consideration in EUR, signed, in decimal notation.
        isin: ISIN identifier.
        fee: Fees in EUR, in decimal notation.
        product: Descriptive product name.

    Returns:
        The operation, with time 10:00.
    """

    return Operation(
        date=day,
        time="10:00",
        isin=isin,
        product=product,
        operation_type=operation_type,
        quantity=quantity,
        amount_eur=Decimal(value=amount),
        fee_eur=Decimal(value=fee),
    )


def make_buy(  # noqa: PLR0913 - test builder
    day: date,
    quantity: int,
    amount: str,
    *,
    isin: str = "ES0000000001",
    fee: str = "0",
    product: str = "TEST",
) -> Operation:
    """
    Build a buy ``Operation`` with ``Decimal`` money.

    Args:
        day: Date of the operation.
        quantity: Units bought or sold.
        amount: Consideration in EUR, signed, in decimal notation.
        isin: ISIN identifier.
        fee: Fees in EUR, in decimal notation.
        product: Descriptive product name.

    Returns:
        The buy operation, with time 10:00.
    """

    return make_operation(
        day=day,
        operation_type=OperationType.BUY,
        quantity=quantity,
        amount=amount,
        isin=isin,
        fee=fee,
        product=product,
    )


def make_sell(  # noqa: PLR0913 - test builder
    day: date,
    quantity: int,
    amount: str,
    *,
    isin: str = "ES0000000001",
    fee: str = "0",
    product: str = "TEST",
) -> Operation:
    """
    Build a sell ``Operation`` with ``Decimal`` money.

    Args:
        day: Date of the operation.
        quantity: Units bought or sold.
        amount: Consideration in EUR, signed, in decimal notation.
        isin: ISIN identifier.
        fee: Fees in EUR, in decimal notation.
        product: Descriptive product name.

    Returns:
        The sell operation, with time 10:00.
    """

    return make_operation(
        day=day,
        operation_type=OperationType.SELL,
        quantity=quantity,
        amount=amount,
        isin=isin,
        fee=fee,
        product=product,
    )


def make_sale(  # noqa: PLR0913 - test builder
    year: int,
    gain_loss: str,
    *,
    month: int = 6,
    day: int = 15,
    isin: str = "ES0000000001",
    product: str = "PROD",
    quantity: int = 1,
    acquisition_cost: str = "100.00",
) -> Sale:
    """
    Build a ``Sale`` carrying the requested gain or loss.

    The transfer value is derived from the acquisition cost so the sale
    is always internally consistent.

    Args:
        year: Year of the sale.
        gain_loss: Gain or loss in EUR, in decimal notation.
        month: Month of the sale.
        day: Day of the sale.
        isin: ISIN identifier.
        product: Descriptive product name.
        quantity: Units sold.
        acquisition_cost: FIFO acquisition cost in EUR, in decimal
            notation.

    Returns:
        ``Sale`` with the given date, amounts and gain/loss.
    """

    gain = Decimal(value=gain_loss)
    cost = Decimal(value=acquisition_cost)

    return Sale(
        date=date(year=year, month=month, day=day),
        isin=isin,
        product=product,
        quantity=quantity,
        acquisition_cost=cost,
        transfer_value=cost + gain,
        gain_loss=gain,
    )


def make_dividend(year: int, gross: str, withholding: str = "0.00") -> DividendIncome:
    """
    Build a ``DividendIncome`` for a given year.

    Args:
        year: Year of the payment.
        gross: Gross amount in EUR, in decimal notation.
        withholding: Withholding in EUR, positive, in decimal notation.

    Returns:
        ``DividendIncome`` with the given date and amounts.
    """

    return DividendIncome(
        date=date(year=year, month=7, day=10),
        isin="ES0000000001",
        product="PROD",
        gross_eur=Decimal(value=gross),
        withholding_eur=Decimal(value=withholding),
    )


def report_for(
    operations: list[Operation], last_date: date | None = None
) -> ReportData:
    """
    Build the 2026 report of some operations, matched by FIFO.

    Args:
        operations: Normalized operations of the statement, oldest
            first.
        last_date: Date of the most recent row of the statement, or
            ``None`` when the statement has no rows.

    Returns:
        The report data of the 2026 exercise.
    """

    sales, _ = calculate_fifo(operations=operations)
    statement = make_statement(operations=operations, last_date=last_date)

    return build_report_data(sales=sales, statement=statement, year=2026)


def wash_sales_of(operations: list[Operation]) -> WashSaleResult:
    """
    Apply the two-month rule to some operations, matched by FIFO.

    Args:
        operations: Normalized operations of the statement, oldest
            first.

    Returns:
        The losses deferred, released and still pending under the rule.
    """

    sales, _ = calculate_fifo(operations=operations)

    return detect_wash_sales(sales=sales, operations=operations)


def make_console() -> tuple[Console, io.StringIO]:
    """
    Create a colorless rich console captured in a ``StringIO``.

    The width is pinned so the substring assertions of the report tests
    never depend on the terminal running them.

    Returns:
        The console and the buffer holding everything it renders.
    """

    buf = io.StringIO()
    console = Console(file=buf, force_terminal=False, no_color=True, width=200)

    return console, buf


def render_report(data: ReportData) -> str:
    """
    Print a report to a captured console and return its text.

    Args:
        data: Report data of the exercise.

    Returns:
        Everything the report prints, as plain text.
    """

    console, buffer = make_console()
    print_report(data=data, console=console)

    return buffer.getvalue()


def connectivity_total(statement: AccountStatement) -> Decimal:
    """
    Add up the connectivity fees of a parsed statement.

    Args:
        statement: Parsed statement.

    Returns:
        Total of the connectivity fees, positive, in EUR.
    """

    return sum(
        (amount for _, amount in statement.connectivity_entries), start=Decimal(value=0)
    )


def table_rows(out: str) -> dict[str, str]:
    """
    Read the two-column tables of a rendered report into label and
    amount.

    Args:
        out: Rendered report as plain text.

    Returns:
        The amount of each row, keyed by its label.
    """

    return {
        line.split(sep="│")[1].strip(): line.split(sep="│")[2].strip()
        for line in out.splitlines()
        if line.count("│") == 3 and "Concepto" not in line
    }
