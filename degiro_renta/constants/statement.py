"""
Format of the Degiro ``Estado de cuenta`` XLSX export: the sheet and
its columns, the notation of the quantities and the descriptions that
tell what each row means.

The columns are 0 Fecha, 1 Hora, 2 Fecha valor, 3 Producto, 4 ISIN,
5 Descripción, 6 Tipo, 7 Variación (currency), 8 Variación (amount),
9 Saldo (currency), 10 Saldo (amount) and 11 ID Orden. The
``Variación`` header label sits over the currency column (7); the
signed amount is the following unlabeled column (8).

Attributes:
    ACCOUNT_SHEET_NAME: Worksheet holding the Degiro account statement
        inside Account.xlsx.
    DATE_COL: Index of the ``Fecha`` column, the row date.
    TIME_COL: Index of the ``Hora`` column, the row time.
    PRODUCT_COL: Index of the ``Producto`` column, the product name.
    ISIN_COL: Index of the ``ISIN`` column.
    DESCRIPTION_COL: Index of the ``Descripción`` column.
    CURRENCY_COL: Index of the currency of the ``Variación``, the
        column under its header label.
    VARIATION_COL: Index of the signed amount of the ``Variación``,
        the unlabeled column after its currency.
    BALANCE_CURRENCY_COL: Index of the currency of the ``Saldo``.
    BALANCE_COL: Index of the amount of the ``Saldo``.
    ORDER_ID_COL: Index of the ``ID Orden`` column.
    MIN_ROW_LEN: Number of columns a data row needs, one past the
        largest column index read unconditionally. Shorter rows are
        truncated or malformed and are skipped.
    THOUSANDS_SEPARATOR: Thousands separator Degiro writes quantities
        with, in the Spanish locale of the export. ``1.081`` is 1081
        units, not a fractional amount.
    QUANTITY_PATTERN: Quantity of units of a buy/sell row. The
        separated form is matched explicitly, group by group, instead
        of accepting any run of digits and dots. A match then converts
        exactly by removing the separators, and a quantity that is not
        a whole number of units does not match at all. The plain
        alternative comes second so ``1.081`` is read as one grouped
        number rather than as the ``1`` in front of it.
    OPERATION_REGEX: Buy/sell row, with the type, the quantity in
        Spanish notation, the product name and the unit price after
        the ``@`` marker, this one with a decimal comma.
    OPERATION_PREFIX_REGEX: Prefix shared by every buy/sell row. Used to
        detect operation rows that ``OPERATION_REGEX`` failed to parse,
        so they are reported instead of silently dropped from the
        fiscal report.
    FEE_DESCRIPTIONS: Fragments of the fees and taxes charged on an
        order.
    CONNECTIVITY_DESCRIPTION: Description of the market data
        subscription, charged to the account and not to any single
        trade.
    EXCHANGE_DESCRIPTION: Fragment identifying both legs of a currency
        exchange.
    WITHHOLDING_DESCRIPTIONS: Descriptions of the tax withheld at source
        on a dividend. Checked before the dividend itself, since their
        text also mentions one.
    DIVIDEND_PREFIXES: Openings of a gross dividend row. Matched as a
        prefix rather than by equality, because Degiro writes variants
        such as ``Dividendo (ajuste)`` or ``Reparto de dividendo``, and
        requiring the exact word ``Dividendo`` left them out of the
        report without a word.
    INTEREST_DESCRIPTIONS: Fragments of the credit/debit interest rows
        on the cash balance.
    FEE_REFUND_DESCRIPTIONS: Description of the promotion that pays
        back the first transaction costs of a new account (up to 100
        EUR, never the currency exchange costs), so it is a refund of
        expenses and not a promotional gain.
    TRANSACTION_COST_PREFIX: Start of the row that charges the
        transaction costs of an order, the only expense that promotion
        pays back. Taxes charged beside it, such as the Spanish
        Transaction Tax, are not part of it.
    OTHER_INCOME_DESCRIPTIONS: Fragments of amounts credited that are
        neither a return on an instrument nor the transmission of one.
    SWEEP_DESCRIPTION: Text of the sweep transfer, the row that moves
        cash between the trading account and the flatexDEGIRO cash
        account. A cash sweep comes as a pair of rows, the sweep
        transfer and its mirror in the cash account, posted at the
        same minute.
    SWEEP_MIRROR_DESCRIPTION: Text of the mirror row of a cash sweep,
        in the cash account.
    CASH_DESCRIPTIONS: Fragments of the rows that only move cash in or
        out of the account, which alter no patrimony and belong in no
        fiscal block.
    DESCRIPTION_KINDS: Description fragments mapped to what they mean,
        in the order they must be tried. A withholding such as
        ``Impuesto sobre dividendo`` holds the fee fragment
        ``Impuesto``, an exchange leg is worded like a deposit or a
        withdrawal (``Ingreso``, ``Retirada``), the connectivity fee
        holds ``Comisión`` and the fee refund holds ``Promoción``. The
        first match wins, so the narrower concept has to come first.
    CASH_INCOME_KINDS: Kinds of row filed by what they mean whether or
        not they carry an ISIN or an order ID, since no group of rows
        reads them.
    REPORTED_APART: Kinds of row that another warning already names
        when no operation, dividend or exchange uses them.
"""

# Standard libraries
import re
from typing import Final

# Own modules
from degiro_renta.domain.statement import StatementRowKind

# Sheet and columns
ACCOUNT_SHEET_NAME: Final[str] = "Estado de cuenta"
DATE_COL: Final[int] = 0
TIME_COL: Final[int] = 1
PRODUCT_COL: Final[int] = 3
ISIN_COL: Final[int] = 4
DESCRIPTION_COL: Final[int] = 5
CURRENCY_COL: Final[int] = 7
VARIATION_COL: Final[int] = 8
BALANCE_CURRENCY_COL: Final[int] = 9
BALANCE_COL: Final[int] = 10
ORDER_ID_COL: Final[int] = 11
MIN_ROW_LEN: Final[int] = VARIATION_COL + 1

# Quantities
THOUSANDS_SEPARATOR: Final[str] = "."
QUANTITY_PATTERN: Final[str] = r"\d{1,3}(?:\.\d{3})+|\d+"

# Descriptions
OPERATION_REGEX: Final[re.Pattern[str]] = re.compile(
    pattern=rf"^(Compra|Venta)\s+({QUANTITY_PATTERN})\s+.*@([\d.,]+)\s+\w+"
)
OPERATION_PREFIX_REGEX: Final[re.Pattern[str]] = re.compile(
    pattern=r"^(Compra|Venta)\s"
)
FEE_DESCRIPTIONS: Final[tuple[str, ...]] = (
    "Costes de transacción",
    "Comisión",
    "Tasa",
    "Impuesto",
    "Transaction Tax",
)
CONNECTIVITY_DESCRIPTION: Final[str] = "Comisión de conectividad con el mercado"
EXCHANGE_DESCRIPTION: Final[str] = "Cambio de Divisa"
WITHHOLDING_DESCRIPTIONS: Final[tuple[str, ...]] = (
    "Retención del dividendo",
    "Impuesto sobre dividendo",
)
DIVIDEND_PREFIXES: Final[tuple[str, ...]] = (
    "Dividendo",
    "Reparto de dividendo",
    "Pago de dividendo",
)
INTEREST_DESCRIPTIONS: Final[tuple[str, ...]] = (
    "Interest",
    "Interés",
    "Intereses",
)
FEE_REFUND_DESCRIPTIONS: Final[tuple[str, ...]] = ("Promoción DEGIRO reembolso",)
TRANSACTION_COST_PREFIX: Final[str] = "Costes de transacción"
OTHER_INCOME_DESCRIPTIONS: Final[tuple[str, ...]] = (
    "Promoción",
    "Bonificación",
    "Reembolso",
)
SWEEP_DESCRIPTION: Final[str] = "Cash Sweep"
SWEEP_MIRROR_DESCRIPTION: Final[str] = "Cuenta de Efectivo en flatexDEGIRO"
CASH_DESCRIPTIONS: Final[tuple[str, ...]] = (
    SWEEP_DESCRIPTION,
    "Deposit",
    "Depósito",
    "Withdrawal",
    "Transferir",
    "Ingreso",
    "Retirada",
    "flatex",
)

# Classification of the rows
DESCRIPTION_KINDS: Final[tuple[tuple[tuple[str, ...], StatementRowKind], ...]] = (
    ((CONNECTIVITY_DESCRIPTION,), StatementRowKind.CONNECTIVITY_FEE),
    ((EXCHANGE_DESCRIPTION,), StatementRowKind.CURRENCY_EXCHANGE),
    (WITHHOLDING_DESCRIPTIONS, StatementRowKind.DIVIDEND_WITHHOLDING),
    (INTEREST_DESCRIPTIONS, StatementRowKind.INTEREST),
    (FEE_REFUND_DESCRIPTIONS, StatementRowKind.FEE_REFUND),
    (OTHER_INCOME_DESCRIPTIONS, StatementRowKind.OTHER_INCOME),
    (FEE_DESCRIPTIONS, StatementRowKind.FEE),
    (CASH_DESCRIPTIONS, StatementRowKind.CASH_MOVEMENT),
)
CASH_INCOME_KINDS: Final[frozenset[StatementRowKind]] = frozenset(
    {
        StatementRowKind.INTEREST,
        StatementRowKind.FEE_REFUND,
        StatementRowKind.OTHER_INCOME,
    }
)
REPORTED_APART: Final[frozenset[StatementRowKind]] = frozenset(
    {StatementRowKind.CURRENCY_EXCHANGE, StatementRowKind.UNKNOWN}
)
