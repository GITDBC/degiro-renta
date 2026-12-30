"""
Tests of the parser of the Degiro account statement: operations,
connectivity fees, amounts, quantities and partial executions.

Attributes:
    EXPECTED_OPS_COUNT: Operations in the sample statement, one EUR
        buy, two USD buys and one USD sell.
    EXPECTED_EUR_BUY_QUANTITY: Units of the direct EUR buy of the
        sample statement.
    EXPECTED_USD_BUY_QUANTITY: Units of each USD buy of the sample
        statement.
    EXPECTED_SELL_QUANTITY: Units of the USD sell of the sample
        statement.
    EXPECTED_PARTIAL_OPS: Operations a partially executed order is
        split into.
    PARTIAL_TOTAL_SHARES: Units of the partially executed order.
    PARTIAL_MAJOR_SHARES: Units of the larger execution of the
        partially executed order.
    PARTIAL_MINOR_SHARES: Units of the smaller execution of the
        partially executed order.
    THOUSANDS_PARTIAL_MAJOR_SHARES: Units of the larger execution of
        the partially executed order written with a thousands
        separator.
    THOUSANDS_PARTIAL_MINOR_SHARES: Units of the smaller execution of
        the partially executed order written with a thousands
        separator.
    THOUSANDS_PARTIAL_TOTAL_SHARES: Units of the partially executed
        order written with a thousands separator.
    ParsedAccount: Operations of the sample statement and the total of
        its connectivity fees.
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
from degiro_renta import parse_account_xlsx
from degiro_renta.domain.operations import Operation, OperationType
from degiro_renta.parsing.values import amount_to_decimal, quantity_to_int
from tests.conftest import account_row, connectivity_total, write_account_xlsx

EXPECTED_OPS_COUNT: Final[int] = 4
EXPECTED_EUR_BUY_QUANTITY: Final[int] = 10
EXPECTED_USD_BUY_QUANTITY: Final[int] = 10
EXPECTED_SELL_QUANTITY: Final[int] = 15
EXPECTED_PARTIAL_OPS: Final[int] = 2
PARTIAL_TOTAL_SHARES: Final[int] = 145
PARTIAL_MAJOR_SHARES: Final[int] = 137
PARTIAL_MINOR_SHARES: Final[int] = 8
THOUSANDS_PARTIAL_MAJOR_SHARES: Final[int] = 1500
THOUSANDS_PARTIAL_MINOR_SHARES: Final[int] = 500
THOUSANDS_PARTIAL_TOTAL_SHARES: Final[int] = 2000

type ParsedAccount = tuple[tuple[Operation, ...], Decimal]


class TestParser:
    """
    Tests of the parsing of the Degiro account statement into
    operations, connectivity fees and quantity and amount values.
    """

    def test_parse_counts_operations(self, parsed: ParsedAccount) -> None:
        """
        Verify the parser detects 4 operations (1 EUR + 2 USD buy + 1
        sell).

        Args:
            parsed: Sample XLSX parsed once per module, as its
                operations and the total of its connectivity fees.

        Returns:
            None.
        """

        ops, _ = parsed

        assert len(ops) == EXPECTED_OPS_COUNT

    def test_parse_chronological_order(self, parsed: ParsedAccount) -> None:
        """
        Verify the operations are returned sorted by date and time.

        Args:
            parsed: Sample XLSX parsed once per module, as its
                operations and the total of its connectivity fees.

        Returns:
            None.
        """

        ops, _ = parsed
        dates = [o.date for o in ops]

        assert dates == sorted(dates)
        assert ops[0].date == date(year=2026, month=2, day=1)
        assert ops[-1].date == date(year=2026, month=6, day=10)

    def test_parse_direct_eur_buy(self, parsed: ParsedAccount) -> None:
        """
        Verify a EUR buy is parsed with direct amount and fee.

        Args:
            parsed: Sample XLSX parsed once per module, as its
                operations and the total of its connectivity fees.

        Returns:
            None.
        """

        ops, _ = parsed
        eur_buy = next(o for o in ops if o.isin == "IE0000000099")

        assert eur_buy.operation_type == OperationType.BUY
        assert eur_buy.quantity == EXPECTED_EUR_BUY_QUANTITY
        assert eur_buy.amount_eur == Decimal(value="-100.00")
        assert eur_buy.fee_eur == Decimal(value="-1.00")

    def test_parse_usd_buy_uses_real_eur_amount(self, parsed: ParsedAccount) -> None:
        """
        Verify a USD buy uses the EUR amount from the currency exchange.

        Args:
            parsed: Sample XLSX parsed once per module, as its
                operations and the total of its connectivity fees.

        Returns:
            None.
        """

        ops, _ = parsed
        usd_buy = next(
            o
            for o in ops
            if o.isin == "US0000000001"
            and o.operation_type == OperationType.BUY
            and o.quantity == EXPECTED_USD_BUY_QUANTITY
            and o.date == date(year=2026, month=2, day=15)
        )

        assert usd_buy.amount_eur == Decimal(value="-200.00")
        assert usd_buy.fee_eur == Decimal(value="-1.00")

    def test_parse_usd_sell(self, parsed: ParsedAccount) -> None:
        """
        Verify a USD sell is parsed with its EUR amount and fee.

        Args:
            parsed: Sample XLSX parsed once per module, as its
                operations and the total of its connectivity fees.

        Returns:
            None.
        """

        ops, _ = parsed
        sell = next(o for o in ops if o.operation_type == OperationType.SELL)

        assert sell.isin == "US0000000001"
        assert sell.quantity == EXPECTED_SELL_QUANTITY
        assert sell.amount_eur == Decimal(value="450.00")
        assert sell.fee_eur == Decimal(value="-1.00")

    def test_parse_connectivity_fee_separate(self, parsed: ParsedAccount) -> None:
        """
        Verify connectivity fees are aggregated apart from operations.

        Args:
            parsed: Sample XLSX parsed once per module, as its
                operations and the total of its connectivity fees.

        Returns:
            None.
        """

        _, connectivity_fees = parsed

        assert connectivity_fees == Decimal(value="2.50")

    def test_parse_amount_exact_precision(self, tmp_path: Path) -> None:
        """
        Verify an XLSX amount keeps exact precision (no European
        stripping).

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1 Foo@1250.4 EUR (ESQUOTE000)",
                currency="EUR",
                amount=1250.4,
                isin="ESQUOTE000",
                order_id="ORD-PREC",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "prec.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert ops[0].amount_eur == Decimal(value="1250.4")
        # The European parser would strip the dot and yield 12504.
        assert ops[0].amount_eur != Decimal(value="12504")

    def test_parse_subcent_amount_precision(self, tmp_path: Path) -> None:
        """
        Verify sub-cent XLSX amounts convert without float artifacts.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1 Foo@1 EUR (ESQUOTE000)",
                currency="EUR",
                amount=-2468.1357,
                isin="ESQUOTE000",
                order_id="ORD-SUBCENT",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "subcent.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert ops[0].amount_eur == Decimal(value="-2468.1357")

    @pytest.mark.parametrize(
        argnames=("raw", "expected"),
        argvalues=[("", Decimal(value=0)), ("2045.35", Decimal(value="2045.35"))],
        ids=["empty-cell-is-zero", "dot-decimal-text"],
    )
    def test_amount_to_decimal_converts_valid_text(
        self, raw: str, expected: Decimal
    ) -> None:
        """
        Verify an amount cell converts to the exact expected
        ``Decimal``.

        A blank cell is zero, and dot-decimal text keeps its full
        precision instead of being read as European notation.

        Args:
            raw: Text of the value as written in the statement.
            expected: Value the conversion must return.

        Returns:
            None.
        """

        assert amount_to_decimal(text=raw) == expected

    def test_amount_to_decimal_invalid_input_raises_valueerror(self) -> None:
        """
        Verify a non-numeric amount raises a chained ``ValueError``.

        Returns:
            None.
        """

        with pytest.raises(
            expected_exception=ValueError, match="Importe no numérico"
        ) as error:
            amount_to_decimal(text="not-a-number")

        assert error.value.__cause__ is not None

    def test_parse_multiple_fee_rows_same_order(self, tmp_path: Path) -> None:
        """
        Verify several fee rows under one order are summed exactly.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Foo@10 EUR (ESMULTI0001)",
                currency="EUR",
                amount=-100.0,
                isin="ESMULTI0001",
                order_id="ORD-FEES",
            ),
            account_row(
                description="Spanish Transaction Tax",
                currency="EUR",
                amount=-1.5,
                isin="ESMULTI0001",
                order_id="ORD-FEES",
            ),
            account_row(
                description="Spanish Transaction Tax",
                currency="EUR",
                amount=-2.5,
                isin="ESMULTI0001",
                order_id="ORD-FEES",
            ),
            account_row(
                description="Costes de transacción y/o externos de DEGIRO",
                currency="EUR",
                amount=-1.0,
                isin="ESMULTI0001",
                order_id="ORD-FEES",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "fees.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1
        assert ops[0].fee_eur == Decimal(value="-5.0")

    def test_parse_partial_executions_proportional_fees(self, tmp_path: Path) -> None:
        """
        Verify partial executions split fees proportionally by quantity.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 137 Bar@2 EUR (ESPARTIAL01)",
                currency="EUR",
                amount=-274.0,
                isin="ESPARTIAL01",
                order_id="ORD-PARTIAL",
            ),
            account_row(
                description="Compra 8 Bar@2 EUR (ESPARTIAL01)",
                currency="EUR",
                amount=-16.0,
                isin="ESPARTIAL01",
                order_id="ORD-PARTIAL",
            ),
            account_row(
                description="Costes de transacción y/o externos de DEGIRO",
                currency="EUR",
                amount=-3.9,
                isin="ESPARTIAL01",
                order_id="ORD-PARTIAL",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "partial.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == EXPECTED_PARTIAL_OPS
        by_qty = {o.quantity: o for o in ops}
        total_fee = Decimal(value="-3.9")

        major = by_qty[PARTIAL_MAJOR_SHARES]
        minor = by_qty[PARTIAL_MINOR_SHARES]

        assert major.amount_eur == Decimal(value="-274.0")
        assert minor.amount_eur == Decimal(value="-16.0")
        assert major.fee_eur == total_fee * Decimal(
            value=PARTIAL_MAJOR_SHARES
        ) / Decimal(value=PARTIAL_TOTAL_SHARES)
        assert minor.fee_eur == total_fee * Decimal(
            value=PARTIAL_MINOR_SHARES
        ) / Decimal(value=PARTIAL_TOTAL_SHARES)
        # Fees reconstruct exactly to the original total.
        assert major.fee_eur + minor.fee_eur == total_fee

    def test_parse_row_wrap_orphan_discarded(self, tmp_path: Path) -> None:
        """
        Verify a description-wrap row without ISIN/Order ID is
        discarded.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Foo@10 EUR (ESORPHAN001)",
                currency="EUR",
                amount=-100.0,
                isin="ESORPHAN001",
                order_id="ORD-WRAP",
            ),
            # Wrap artifact: only a description, no ISIN and no Order
            # ID.
            account_row(description="Bank: 120,50 EUR"),
        ]
        path = write_account_xlsx(path=tmp_path / "wrap.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1
        assert ops[0].isin == "ESORPHAN001"

    def test_parse_single_header_not_double_counted(self, tmp_path: Path) -> None:
        """
        Verify the worksheet header is not parsed as an operation.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Foo@10 EUR (ESHEADER001)",
                currency="EUR",
                amount=-100.0,
                isin="ESHEADER001",
                order_id="ORD-HDR",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "header.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1

    def test_usd_operation_without_currency_exchange_is_excluded(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A USD trade with no exchange row steps aside instead of
        aborting.

        That is what a Manual FX account looks like. The order settles
        against a balance already held in the currency, so the statement
        never says what it cost in euros. Raising threw away a whole
        report over one order, and guessing a rate would invent a figure
        for a tax return, so the ISIN is reported and left out.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Fake@10 USD (US0000000099)",
                currency="USD",
                amount=-100.0,
                isin="US0000000099",
                order_id="ORD-1",
            ),
            account_row(
                description="Compra 5 Real@10 EUR (ES0000000001)",
                currency="EUR",
                amount=-50.0,
                isin="ES0000000001",
                order_id="ORD-2",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "nofx.xlsx", rows=rows)

        with caplog.at_level(level=logging.WARNING):
            statement = parse_account_xlsx(path=path)

        # The euro order survives; only the unvaluable ISIN is dropped.
        assert [operation.isin for operation in statement.operations] == [
            "ES0000000001"
        ]
        assert [item.isin for item in statement.unvalued_operations] == ["US0000000099"]
        assert "sin contravalor en EUR" in caplog.text

    def test_unvalued_trade_drops_the_whole_isin(self, tmp_path: Path) -> None:
        """
        One unvaluable order excludes every operation of its ISIN.

        Keeping the euro half would match sales against lots that are
        not all there, publishing a gain computed on an incomplete cost.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 10 Fake@10 EUR (US0000000099)",
                currency="EUR",
                amount=-100.0,
                isin="US0000000099",
                order_id="ORD-EUR",
            ),
            account_row(
                description="Compra 10 Fake@10 USD (US0000000099)",
                currency="USD",
                amount=-100.0,
                isin="US0000000099",
                order_id="ORD-USD",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "mixed.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert statement.operations == ()
        assert len(statement.unvalued_operations) == 1

    def test_parse_orphan_row_without_isin_or_order(self, tmp_path: Path) -> None:
        """
        Verify rows without ISIN or Order ID are discarded.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(description="Texto sin clasificar", currency="EUR", amount=-1.0)
        ]
        path = write_account_xlsx(path=tmp_path / "orphan.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)
        ops, fees = statement.operations, connectivity_total(statement=statement)

        assert ops == ()
        assert fees == Decimal(value=0)

    def test_parse_group_without_buy_sell_header(self, tmp_path: Path) -> None:
        """
        Verify a group without a main Buy/Sell row is discarded.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Costes de transacción",
                currency="EUR",
                amount=-1.0,
                isin="IE0000000077",
                order_id="ORD-X",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "feeonly.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert ops == ()

    def test_parse_header_only(self, tmp_path: Path) -> None:
        """
        Verify a statement with only the header yields no operations
        and no connectivity fees.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        path = write_account_xlsx(path=tmp_path / "empty.xlsx", rows=[])

        statement = parse_account_xlsx(path=path)
        ops, fees = statement.operations, connectivity_total(statement=statement)

        assert ops == ()
        assert fees == Decimal(value=0)

    def test_parse_malformed_amount_row_is_skipped(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        Verify a row with an unparseable amount is skipped with a
        warning.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1 Foo@1 EUR (ESMALFORM01)",
                currency="EUR",
                amount="N/A",
                isin="ESMALFORM01",
                order_id="ORD-MAL",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "malformed.xlsx", rows=rows)

        with caplog.at_level(level=logging.WARNING):
            statement = parse_account_xlsx(path=path)
        ops, fees = statement.operations, connectivity_total(statement=statement)

        assert ops == ()
        assert fees == Decimal(value=0)
        assert "importe inválido" in caplog.text.lower()

    @pytest.mark.parametrize(
        argnames=("raw", "expected"),
        argvalues=[
            ("10", 10),
            ("1.203", 1203),
            ("3.000", 3000),
            ("1234", 1234),
            ("1.234.567", 1234567),
        ],
        ids=[
            "plain-two-digits",
            "thousands-separated",
            "thousands-separated-round",
            "four-digits-unseparated",
            "millions-separated",
        ],
    )
    def test_quantity_to_int_reads_spanish_thousands(
        self, raw: str, expected: int
    ) -> None:
        """
        Verify the quantity converts with the dot read as a separator.

        Degiro writes the quantity in the Spanish locale, so ``1.203``
        is 1203 units. The conversion removes the separators explicitly
        and never consults the environment locale.

        Args:
            raw: Text of the value as written in the statement.
            expected: Value the conversion must return.

        Returns:
            None.
        """

        assert quantity_to_int(text=raw) == expected

    @pytest.mark.parametrize(
        argnames=("description", "amount", "expected_quantity"),
        argvalues=[
            (
                "Compra 1.203 Qux World Equity UCITS ETF USD "
                "Acc@3,8125 EUR (IE0000000012)",
                -4586.4375,
                1203,
            ),
            (
                "Compra 3.000 Qux World Equity UCITS ETF USD "
                "Acc@3,25 EUR (IE0000000012)",
                -9750.0,
                3000,
            ),
            ("Compra 10 Fake EUR ETF@10 EUR (IE0000000012)", -100.0, 10),
            ("Compra 1234 Fake EUR ETF@1 EUR (IE0000000012)", -1234.0, 1234),
            ("Compra 1.234.567 Fake EUR ETF@1 EUR (IE0000000012)", -1234567.0, 1234567),
            ("Venta 1.500 Fake EUR ETF@2 EUR (IE0000000012)", 3000.0, 1500),
        ],
        ids=[
            "buy-thousands-separated",
            "buy-thousands-separated-round",
            "buy-plain-quantity",
            "buy-four-digits-unseparated",
            "buy-millions-separated",
            "sell-thousands-separated",
        ],
    )
    def test_parse_quantity_with_thousands_separator(
        self, tmp_path: Path, description: str, amount: float, expected_quantity: int
    ) -> None:
        """
        Verify a quantity is parsed whether or not it carries a
        thousands separator.

        The quantity used to be matched as a bare run of digits, so
        every operation Degiro wrote with a thousands separator failed
        to parse and left the fiscal report without its cost of
        acquisition.

        Args:
            tmp_path: Temporary directory unique to the test.
            description: Description of the account-statement row.
            amount: Variation amount (column 8), written to the cell
                unchanged.
            expected_quantity: Units the parsed operation must carry.

        Returns:
            None.
        """

        rows = [
            account_row(
                description=description,
                currency="EUR",
                amount=amount,
                isin="IE0000000012",
                order_id="ORD-QTY",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "quantity.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1
        assert ops[0].quantity == expected_quantity
        assert ops[0].amount_eur == Decimal(value=str(object=amount))

    def test_parse_partial_executions_with_thousands_quantities(
        self, tmp_path: Path
    ) -> None:
        """
        Verify separated quantities split the fees by their real units.

        Reading ``1.500`` as 1 would distribute the fees of a partial
        order by the wrong weights even once the row itself parsed. The
        two tranches are chosen so the split is exact in decimal, which
        is what makes the reconstruction of the original total
        meaningful.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1.500 Bar@2 EUR (ESPARTIAL02)",
                currency="EUR",
                amount=-3000.0,
                isin="ESPARTIAL02",
                order_id="ORD-PARTIAL-K",
            ),
            account_row(
                description="Compra 500 Bar@2 EUR (ESPARTIAL02)",
                currency="EUR",
                amount=-1000.0,
                isin="ESPARTIAL02",
                order_id="ORD-PARTIAL-K",
            ),
            account_row(
                description="Costes de transacción y/o externos de DEGIRO",
                currency="EUR",
                amount=-4.0,
                isin="ESPARTIAL02",
                order_id="ORD-PARTIAL-K",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "partial_k.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == EXPECTED_PARTIAL_OPS
        by_qty = {o.quantity: o for o in ops}
        total_fee = Decimal(value="-4.0")

        major = by_qty[THOUSANDS_PARTIAL_MAJOR_SHARES]
        minor = by_qty[THOUSANDS_PARTIAL_MINOR_SHARES]

        assert major.fee_eur == total_fee * Decimal(
            value=THOUSANDS_PARTIAL_MAJOR_SHARES
        ) / Decimal(value=THOUSANDS_PARTIAL_TOTAL_SHARES)
        assert minor.fee_eur == total_fee * Decimal(
            value=THOUSANDS_PARTIAL_MINOR_SHARES
        ) / Decimal(value=THOUSANDS_PARTIAL_TOTAL_SHARES)
        assert major.fee_eur + minor.fee_eur == total_fee

    def test_parse_fractional_quantity_is_reported_not_rounded(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        Verify a fractional quantity is reported instead of rounded.

        ``Operation.quantity`` holds whole units, so a row buying half a
        unit cannot be represented. Naming it in an error the user can
        act on beats rounding it in silence inside a tax return.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 0,5 Fondo Fraccionado@10 EUR (ESFRAC00001)",
                currency="EUR",
                amount=-5.0,
                isin="ESFRAC00001",
                order_id="ORD-FRAC",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "fractional.xlsx", rows=rows)

        with caplog.at_level(level=logging.ERROR):
            ops = parse_account_xlsx(path=path).operations

        assert ops == ()
        assert "ilegible" in caplog.text
        assert "ESFRAC00001" in caplog.text

    def test_parse_unreadable_row_still_reported_after_quantity_fix(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        Verify a description with no ``@price`` marker is still an
        error.

        Widening the quantity group must not widen what counts as a
        readable operation. A row that is genuinely unparseable has to
        keep reaching the error log instead of entering the report
        half-read.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1.203 Qux World Equity UCITS ETF USD Acc",
                currency="EUR",
                amount=-4586.4375,
                isin="IE0000000012",
                order_id="ORD-NOPRICE",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "noprice.xlsx", rows=rows)

        with caplog.at_level(level=logging.ERROR):
            ops = parse_account_xlsx(path=path).operations

        assert ops == ()
        assert "ilegible" in caplog.text
        assert "NO se" in caplog.text
        assert any(record.levelname == "ERROR" for record in caplog.records)

    def test_parse_decimal_comma_price_survives_quantity_fix(
        self, tmp_path: Path
    ) -> None:
        """
        Verify the ``@3,8125`` price fragment keeps its decimal comma.

        The price group shares the dot with the quantity group but means
        the opposite thing, so the two notations have to stay separate.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Compra 1.203 Qux World Equity UCITS ETF USD "
                "Acc@3,8125 EUR (IE0000000012)",
                currency="EUR",
                amount=-4586.4375,
                isin="IE0000000012",
                order_id="ORD-PRICE",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "price.xlsx", rows=rows)

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == 1
        # 1203 units at 3,8125 EUR each reconstruct the exact
        # consideration.
        assert (
            ops[0].amount_eur
            == Decimal(value=ops[0].quantity) * Decimal(value="3.8125") * -1
        )


def sample_rows() -> list[list[object]]:
    """
    Build a sample statement with four operations and one connectivity
    fee.

    Returns:
        Account-statement rows: one EUR buy, two USD buys, one USD
        sell, and one connectivity fee.
    """

    return [
        # USD sell via currency exchange. As in the real export, the
        # currency that leaves is "Retirada" and the one that enters is
        # "Ingreso".
        account_row(
            description="Retirada Cambio de Divisa",
            currency="USD",
            amount=-450.0,
            isin="US0000000001",
            order_id="ORD-SELL-USD",
            date_str="10-06-2026",
        ),
        account_row(
            description="Ingreso Cambio de Divisa",
            currency="EUR",
            amount=450.0,
            isin="US0000000001",
            order_id="ORD-SELL-USD",
            date_str="10-06-2026",
        ),
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-1.0,
            isin="US0000000001",
            order_id="ORD-SELL-USD",
            date_str="10-06-2026",
        ),
        account_row(
            description="Venta 15 Fake USD ADR@30 USD (US0000000001)",
            currency="USD",
            amount=450.0,
            isin="US0000000001",
            order_id="ORD-SELL-USD",
            date_str="10-06-2026",
        ),
        # USD buy (second) via currency exchange. The euros leave
        # ("Retirada") and the dollars enter ("Ingreso").
        account_row(
            description="Ingreso Cambio de Divisa",
            currency="USD",
            amount=250.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD2",
            date_str="05-03-2026",
        ),
        account_row(
            description="Retirada Cambio de Divisa",
            currency="EUR",
            amount=-250.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD2",
            date_str="05-03-2026",
        ),
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-1.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD2",
            date_str="05-03-2026",
        ),
        account_row(
            description="Compra 10 Fake USD ADR@25 USD (US0000000001)",
            currency="USD",
            amount=-250.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD2",
            date_str="05-03-2026",
        ),
        # USD buy (first) via currency exchange.
        account_row(
            description="Ingreso Cambio de Divisa",
            currency="USD",
            amount=200.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD1",
            date_str="15-02-2026",
            time="09:00",
        ),
        account_row(
            description="Retirada Cambio de Divisa",
            currency="EUR",
            amount=-200.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD1",
            date_str="15-02-2026",
            time="09:00",
        ),
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-1.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD1",
            date_str="15-02-2026",
            time="09:00",
        ),
        account_row(
            description="Compra 10 Fake USD ADR@20 USD (US0000000001)",
            currency="USD",
            amount=-200.0,
            isin="US0000000001",
            order_id="ORD-BUY-USD1",
            date_str="15-02-2026",
            time="09:00",
        ),
        # Connectivity fee (no ISIN, no Order ID).
        account_row(
            description="Comisión de conectividad con el mercado (XETRA) 2025",
            currency="EUR",
            amount=-2.5,
            date_str="10-02-2026",
            time="08:00",
        ),
        # Direct EUR buy.
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-1.0,
            isin="IE0000000099",
            order_id="ORD-BUY-EUR",
            date_str="01-02-2026",
            time="08:00",
        ),
        account_row(
            description="Compra 10 Fake EUR ETF@10 EUR (IE0000000099)",
            currency="EUR",
            amount=-100.0,
            isin="IE0000000099",
            order_id="ORD-BUY-EUR",
            date_str="01-02-2026",
            time="08:00",
        ),
    ]


@pytest.fixture(scope="module")
def parsed(tmp_path_factory: pytest.TempPathFactory) -> ParsedAccount:
    """
    Parse the sample XLSX once per module and reuse the result.

    Args:
        tmp_path_factory: Factory of temporary directories shared by the
            session.

    Returns:
        Operations of the sample, from ``parse_account_xlsx``, and the
        total of its connectivity fees.
    """

    path = tmp_path_factory.mktemp(basename="account") / "Account.xlsx"
    write_account_xlsx(path=path, rows=sample_rows())

    statement = parse_account_xlsx(path=path)

    return statement.operations, connectivity_total(statement=statement)
