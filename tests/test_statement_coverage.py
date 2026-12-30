"""
Tests of the coverage of the account statement, which check that every
row is classified and that the concepts outside the trades are
collected.

Attributes:
    EUR_BUY: A buy that needs no exchange row, used as the surrounding
        noise a real statement always has.
"""

# Standard libraries
import logging
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Final

# 3pps
import pytest

# Own modules
from degiro_renta import calculate_fifo, parse_account_xlsx
from degiro_renta.domain.statement import AccountStatement, StatementRowKind
from degiro_renta.parsing.descriptions import classify_description
from tests.conftest import (
    account_row,
    connectivity_total,
    parse_rows,
    write_account_xlsx,
)

EUR_BUY: Final[list[object]] = account_row(
    description="Compra 10 Foo@10 EUR (ES0000000001)",
    currency="EUR",
    amount=-100.0,
    isin="ES0000000001",
    order_id="ORD-EUR",
)


class TestStatementCoverage:
    """
    Tests of the classification of every statement row and of the
    concepts collected apart from the trades: unrecognized rows,
    interest, promotions and currency conversions.
    """

    @pytest.mark.parametrize(
        argnames=("description", "expected"),
        argvalues=[
            ("Compra 10 Foo@10 EUR (ES0000000001)", StatementRowKind.OPERATION),
            ("Venta 10 Foo@10 EUR (ES0000000001)", StatementRowKind.OPERATION),
            ("Costes de transacción y/o externos de DEGIRO", StatementRowKind.FEE),
            ("Spanish Transaction Tax", StatementRowKind.FEE),
            (
                "Comisión de conectividad con el mercado 2026 (Nasdaq - NDQ)",
                StatementRowKind.CONNECTIVITY_FEE,
            ),
            ("Ingreso Cambio de Divisa", StatementRowKind.CURRENCY_EXCHANGE),
            ("Retirada Cambio de Divisa", StatementRowKind.CURRENCY_EXCHANGE),
            ("Dividendo", StatementRowKind.DIVIDEND),
            ("Dividendo (ajuste)", StatementRowKind.DIVIDEND),
            ("Reparto de dividendo", StatementRowKind.DIVIDEND),
            ("Retención del dividendo", StatementRowKind.DIVIDEND_WITHHOLDING),
            ("Impuesto sobre dividendo", StatementRowKind.DIVIDEND_WITHHOLDING),
            ("Flatex Interest Income", StatementRowKind.INTEREST),
            ("Promoción DEGIRO reembolso", StatementRowKind.FEE_REFUND),
            ("Promoción DEGIRO bienvenida", StatementRowKind.OTHER_INCOME),
            ("Degiro Cash Sweep Transfer", StatementRowKind.CASH_MOVEMENT),
            ("flatex Deposit", StatementRowKind.CASH_MOVEMENT),
            (
                "Transferir a su Cuenta de Efectivo en flatexDEGIRO Bank: 100 EUR",
                StatementRowKind.CASH_MOVEMENT,
            ),
            ("Buy 10 Foo@10 EUR (ES0000000001)", StatementRowKind.UNKNOWN),
            ("Algo que Degiro invente mañana", StatementRowKind.UNKNOWN),
        ],
    )
    def test_every_description_lands_on_a_kind(
        self, description: str, expected: StatementRowKind
    ) -> None:
        """
        Each description of a real statement resolves to what it means.

        The narrow concepts win over the broad ones: a withholding names
        a dividend, a connectivity fee is worded like a fee, and an
        exchange leg like a deposit.

        Args:
            description: Description of the account-statement row.
            expected: Kind the description must resolve to.

        Returns:
            None.
        """

        assert classify_description(description=description) is expected

    def test_unrecognized_rows_are_reported(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A description the parser does not know is warned about.

        Dropping it in silence is how an export in another language
        yields a report that declares nothing and looks like a quiet
        year.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Movimiento inventado", currency="EUR", amount=42.0
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "unknown.xlsx", rows=rows)

        with caplog.at_level(level=logging.WARNING):
            statement = parse_account_xlsx(path=path)

        assert len(statement.unclassified_rows) == 1
        assert statement.unclassified_rows[0].description == "Movimiento inventado"
        assert "no se han podido clasificar" in caplog.text
        assert "1 fila(s)" in caplog.text
        warning_records = [
            record for record in caplog.records if record.levelname == "WARNING"
        ]
        assert (
            sum(
                "no se han podido clasificar" in record.message
                for record in warning_records
            )
            == 1
        ), "the unclassified count must be logged once, not duplicated per row"

    def test_a_statement_with_nothing_recognizable_says_so(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        An unparseable export warns instead of reporting an empty year.

        This is what an English statement looks like, and an empty
        report is indistinguishable from a year with no activity.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Buy 10 Foo@10 EUR (ES0000000001)",
                currency="EUR",
                amount=-100.0,
                isin="ES0000000001",
                order_id="ORD-1",
            ),
            account_row(
                description="Dividend", currency="EUR", amount=9.0, isin="ES0000000021"
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "english.xlsx", rows=rows)

        with caplog.at_level(level=logging.WARNING):
            statement = parse_account_xlsx(path=path)

        assert statement.operations == ()
        assert statement.dividends == ()
        # Belonging to an order is not being read. Both rows are named.
        assert len(statement.unclassified_rows) == 2
        assert "no se han podido clasificar" in caplog.text
        assert "No se ha reconocido ninguna compra" in caplog.text

    def test_interest_is_collected_by_sign(self, tmp_path: Path) -> None:
        """
        Credit interest is income and debit interest is a cost.

        Both used to be discarded, so real capital income never reached
        the savings base.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Flatex Interest Income", currency="EUR", amount=4.5
            ),
            account_row(
                description="Flatex Interest Income", currency="EUR", amount=-1.25
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "interest.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        amounts = [amount for _, amount in statement.interest_entries]

        assert sum(amount for amount in amounts if amount >= 0) == Decimal(value="4.5")
        assert -sum(amount for amount in amounts if amount < 0) == Decimal(value="1.25")

    def test_promotions_are_collected_verbatim(self, tmp_path: Path) -> None:
        """
        A promotion that is not a refund is kept with its own wording.

        What it is depends on why the broker paid it, which the
        statement does not say, so the report shows it and lets the
        reader decide.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Promoción DEGIRO bienvenida",
                currency="EUR",
                amount=27.0,
                date_str="03-04-2026",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "promo.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert len(statement.other_income) == 1
        assert statement.other_income[0].amount_eur == Decimal(value="27")
        assert statement.other_income[0].date == date(year=2026, month=4, day=3)
        assert statement.other_income[0].description == "Promoción DEGIRO bienvenida"

    def test_a_conversion_with_no_trade_is_reported(self, tmp_path: Path) -> None:
        """
        A bare currency swap travels apart from the trades.

        Its exchange difference is imputed when the currency is
        converted (art. 14.2.e LIRPF) and has no trade value to hide
        inside.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Ingreso Cambio de Divisa",
                currency="EUR",
                amount=0.01,
                date_str="22-01-2026",
                time="07:10",
            ),
            account_row(
                description="Retirada Cambio de Divisa",
                currency="USD",
                amount=-0.01,
                date_str="22-01-2026",
                time="07:10",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "loose_fx.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert len(statement.currency_conversions) == 1

        conversion = statement.currency_conversions[0]

        assert conversion.date == date(year=2026, month=1, day=22)
        assert conversion.eur_amount == Decimal(value="0.01")
        assert conversion.foreign_amount == Decimal(value="-0.01")
        assert conversion.foreign_currency == "USD"

    def test_a_conversion_that_settles_a_trade_is_not_reported_apart(
        self,
        tmp_path: Path,
    ) -> None:
        """
        The exchange of a purchase is already inside its acquisition
        value.

        Reporting it again as a standalone swap would invite declaring
        the same alteration twice.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1 Fake@23.40 USD (US0000000099)",
                currency="USD",
                amount=-23.4,
                isin="US0000000099",
                order_id="ORD-FX",
            ),
            account_row(
                description="Ingreso Cambio de Divisa",
                currency="USD",
                amount=23.4,
                isin="US0000000099",
                order_id="ORD-FX",
            ),
            account_row(
                description="Retirada Cambio de Divisa",
                currency="EUR",
                amount=-20.06,
                isin="US0000000099",
                order_id="ORD-FX",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "trade_fx.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert statement.currency_conversions == ()
        assert statement.operations[0].amount_eur == Decimal(value="-20.06")

    def test_interest_that_names_an_instrument_is_still_income(
        self, tmp_path: Path
    ) -> None:
        """
        An interest row is capital income whether or not Degiro writes
        an ISIN on it. Grouping it with the rows of that ISIN would
        lose it, since a group only reads trades, fees, exchanges and
        dividends.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Flatex Interest Income",
                currency="EUR",
                amount=3.1,
                isin="IE0000000001",
                date_str="01-10-2026",
            ),
        ]

        statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert statement.interest_entries == (
            (date(year=2026, month=10, day=1), Decimal(value="3.1")),
        )

    def test_a_promotion_with_an_order_id_is_still_reported(
        self, tmp_path: Path
    ) -> None:
        """
        A promotion booked with an order ID is shown with the other
        amounts credited, instead of disappearing inside the rows of
        that order.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Promoción DEGIRO bienvenida",
                currency="EUR",
                amount=20.0,
                order_id="ORD-EUR",
            ),
        ]

        statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert [item.amount_eur for item in statement.other_income] == [
            Decimal(value="20")
        ]
        assert len(statement.operations) == 1

    def test_rows_that_no_operation_uses_are_reported(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A cost charged on an order whose trade is not in the statement
        is recognized, but nothing in the report uses it. The warning
        names it with its amount and date, instead of leaving it out in
        silence.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Costes de transacción y/o externos de DEGIRO",
                currency="EUR",
                amount=-2.0,
                isin="ES0000000009",
                order_id="ORD-CANCELLED",
                date_str="05-05-2026",
            ),
        ]

        with caplog.at_level(level=logging.WARNING):
            parse_rows(tmp_path=tmp_path, rows=rows)

        assert "1 fila(s) del extracto no forman parte" in caplog.text
        assert "de -2 EUR (05-05-2026)" in caplog.text

    def test_an_exchange_with_one_leg_is_reported(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A currency exchange whose other leg is missing cannot be valued.
        No conversion is made up from it, and the warning says which
        row was left out.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            EUR_BUY,
            account_row(
                description="Ingreso Cambio de Divisa",
                currency="EUR",
                amount=10.0,
                date_str="22-01-2026",
                time="07:10",
            ),
        ]

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert statement.currency_conversions == ()
        assert "22-01-2026 a las 07:10 solo tiene la fila" in caplog.text
        assert "no forman parte" not in caplog.text

    def test_every_euro_of_a_realistic_statement_is_accounted_for(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        Parse a year with the shapes of a real export: deposits and cash
        sweeps, a purchase in USD with its exchange legs, a purchase
        filled in two executions with one tax per execution, an
        intraday trade whose tax is refunded the next day, the fee
        refund promotion, a dividend with its withholding, interest of
        zero, connectivity fees and a loose exchange of one cent. Every
        euro the statement moves, apart from the deposits and sweeps,
        reaches one concept of the statement, and nothing is reported
        as left out.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = realistic_statement_rows()

        with caplog.at_level(level=logging.WARNING):
            statement = parse_rows(tmp_path=tmp_path, rows=rows)

        assert statement_euros(statement=statement) == written_euros(rows=rows)
        assert "no forman parte" not in caplog.text
        assert "no se han podido clasificar" not in caplog.text

        sales, lots = calculate_fifo(operations=statement.operations)

        assert [(sale.isin, sale.gain_loss) for sale in sales] == [
            ("ES0000000002", Decimal(value="1.20"))
        ]
        assert sum(lot.quantity for lot in lots["ES0000000003"]) == 18
        assert sum(lot.quantity for lot in lots["CA0000000001"]) == 60
        assert [
            (dividend.gross_eur, dividend.withholding_eur, dividend.domestic)
            for dividend in statement.dividends
        ] == [(Decimal(value="32.4"), Decimal(value="6.16"), True)]
        assert statement.other_income == ()
        assert connectivity_total(statement=statement) == Decimal(value="5")
        assert [c.eur_amount for c in statement.currency_conversions] == [
            Decimal(value="0.01")
        ]


def realistic_statement_rows() -> list[list[object]]:
    """
    Build a year of statement rows with the shapes of a real Degiro
    export, newest first: cash sweeps and a deposit, an intraday trade
    whose Spanish Transaction Tax is refunded the next day, a purchase
    filled in two executions, a purchase in USD settled through its
    exchange legs, the fee refund promotion, a Spanish dividend, an
    interest credit of zero, connectivity fees and a loose exchange.

    Returns:
        Data rows, each with twelve cell values.
    """

    def order_rows(
        order: str,
        day: str,
        time: str,
        isin: str,
        lines: list[tuple[str, str, float]],
    ) -> list[list[object]]:
        """
        Build the rows of one order, all sharing its ID, date and ISIN.

        Args:
            order: Order ID shared by the rows.
            day: Date of the rows in ``dd-mm-yyyy`` format.
            time: Time in ``HH:MM`` format.
            isin: ISIN identifier of the instrument.
            lines: Description, currency and amount of each row.

        Returns:
            The rows of the order.
        """

        return [
            account_row(
                description=description,
                currency=currency,
                amount=amount,
                isin=isin,
                order_id=order,
                date_str=day,
                time=time,
            )
            for description, currency, amount in lines
        ]

    cost = "Costes de transacción y/o externos de DEGIRO"
    tax = "Spanish Transaction Tax"

    return [
        account_row(
            description=(
                "Transferir desde su Cuenta de Efectivo en flatexDEGIRO Bank: 500 EUR"
            ),
            date_str="18-12-2026",
            time="21:05",
        ),
        account_row(
            description="Degiro Cash Sweep Transfer",
            currency="EUR",
            amount=500.0,
            date_str="18-12-2026",
            time="21:05",
        ),
        account_row(
            description="Retención del dividendo",
            currency="EUR",
            amount=-6.16,
            isin="ES0000000004",
            date_str="04-12-2026",
            time="08:15",
        ),
        account_row(
            description="Dividendo",
            currency="EUR",
            amount=32.4,
            isin="ES0000000004",
            date_str="04-12-2026",
            time="08:15",
        ),
        account_row(
            description=(
                "Comisión de conectividad con el mercado 2026 (Euronext Paris - EPA)"
            ),
            currency="EUR",
            amount=-2.5,
            date_str="01-12-2026",
        ),
        account_row(
            description=tax,
            currency="EUR",
            amount=1.8,
            isin="ES0000000002",
            date_str="20-10-2026",
            time="19:58",
        ),
        *order_rows(
            order="SELL-INTRADAY",
            day="19-10-2026",
            time="15:31",
            isin="ES0000000002",
            lines=[
                (cost, "EUR", -2.0),
                ("Venta 20 Foo SA@45,38 EUR (ES0000000002)", "EUR", 907.6),
            ],
        ),
        *order_rows(
            order="BUY-INTRADAY",
            day="19-10-2026",
            time="09:47",
            isin="ES0000000002",
            lines=[
                (tax, "EUR", -1.8),
                (cost, "EUR", -2.0),
                ("Compra 20 Foo SA@45,12 EUR (ES0000000002)", "EUR", -902.4),
            ],
        ),
        account_row(
            description="Flatex Interest Income",
            currency="EUR",
            amount=0.0,
            date_str="01-10-2026",
        ),
        *order_rows(
            order="BUY-TWO-FILLS",
            day="12-05-2026",
            time="10:03",
            isin="ES0000000003",
            lines=[
                (tax, "EUR", -0.66),
                (tax, "EUR", -0.66),
                (cost, "EUR", -2.0),
                ("Compra 9 Bar SA@36,4 EUR (ES0000000003)", "EUR", -327.6),
                ("Compra 9 Bar SA@36,4 EUR (ES0000000003)", "EUR", -327.6),
            ],
        ),
        account_row(
            description="Promoción DEGIRO reembolso",
            currency="EUR",
            amount=2.0,
            date_str="08-04-2026",
        ),
        account_row(
            description="Comisión de conectividad con el mercado 2026 (Nasdaq - NDQ)",
            currency="EUR",
            amount=-2.5,
            date_str="02-03-2026",
        ),
        *order_rows(
            order="BUY-USD",
            day="17-02-2026",
            time="16:42",
            isin="CA0000000001",
            lines=[
                ("Ingreso Cambio de Divisa", "USD", 249.0),
                ("Retirada Cambio de Divisa", "EUR", -212.82),
                (cost, "EUR", -2.0),
                ("Compra 60 Baz Inc@4,15 USD (CA0000000001)", "USD", -249.0),
            ],
        ),
        account_row(
            description="Ingreso Cambio de Divisa",
            currency="EUR",
            amount=0.01,
            date_str="22-01-2026",
            time="07:10",
        ),
        account_row(
            description="Retirada Cambio de Divisa",
            currency="USD",
            amount=-0.01,
            date_str="22-01-2026",
            time="07:10",
        ),
        account_row(
            description="flatex Deposit",
            currency="EUR",
            amount=3000.0,
            date_str="05-01-2026",
        ),
    ]


def written_euros(rows: list[list[object]]) -> Decimal:
    """
    Add up the euros the rows move, apart from the cash movements
    (deposits, withdrawals and sweeps), which alter no tax figure.

    Args:
        rows: Data rows, each with twelve cell values.

    Returns:
        Sum of the EUR amounts of the rows that are not cash movements.
    """

    return sum(
        (
            Decimal(value=str(object=row[8]))
            for row in rows
            if row[7] == "EUR"
            and classify_description(description=str(object=row[5]))
            is not StatementRowKind.CASH_MOVEMENT
        ),
        start=Decimal(value=0),
    )


def statement_euros(statement: AccountStatement) -> Decimal:
    """
    Add up the euros of every concept the parsed statement carries, as
    they move the cash: trades with their costs, dividends net of
    withholding, other income, interest, connectivity fees and loose
    currency exchanges.

    Args:
        statement: Parsed statement.

    Returns:
        Sum of the euros of the concepts of the statement.
    """

    concepts = [
        *(op.amount_eur + op.fee_eur for op in statement.operations),
        *(d.gross_eur - d.withholding_eur for d in statement.dividends),
        *(item.amount_eur for item in statement.other_income),
        *(amount for _, amount in statement.interest_entries),
        *(c.eur_amount for c in statement.currency_conversions),
        -connectivity_total(statement=statement),
    ]

    return sum(concepts, start=Decimal(value=0))
