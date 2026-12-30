"""
Tests of dividend parsing, of the withholding totals and of the
integration of dividends and interest into the savings base.

Attributes:
    GROSS: Gross amount of the synthetic dividend, in EUR.
    WITHHELD: Withholding of the synthetic dividend, in EUR.
    EXPECTED_DIVIDENDS: Number of dividends in the statement with two
        payments.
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
from degiro_renta.calculation.dividends import (
    domestic_withholdings,
    foreign_withholdings,
    total_dividend_income,
)
from degiro_renta.calculation.savings_base import integrate_savings_base
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.income import DividendIncome
from degiro_renta.domain.savings import SavingsBase
from tests.conftest import account_row, write_account_xlsx

GROSS: Final[Decimal] = Decimal(value="12")
WITHHELD: Final[Decimal] = Decimal(value="2.28")
EXPECTED_DIVIDENDS: Final[int] = 2


class TestDividends:
    """
    Tests of dividend parsing and of the savings base the dividends
    join.
    """

    def test_dividend_and_withholding_are_parsed(self, tmp_path: Path) -> None:
        """
        A dividend row and its withholding become one
        ``DividendIncome``.

        Both used to be discarded because the group carried no buy/sell
        header, leaving the savings base understated.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        path = write_account_xlsx(path=tmp_path / "dividend.xlsx", rows=dividend_rows())

        statement = parse_account_xlsx(path=path)

        assert statement.operations == ()
        assert len(statement.dividends) == 1

        dividend = statement.dividends[0]

        assert dividend.date == date(year=2026, month=7, day=10)
        assert dividend.isin == "ES0000000021"
        assert dividend.product == "FOO SA"
        assert dividend.gross_eur == GROSS
        assert dividend.withholding_eur == WITHHELD
        assert dividend.net_eur == GROSS - WITHHELD

    def test_dividends_are_sorted_by_date(self, tmp_path: Path) -> None:
        """
        Dividends are returned in chronological order.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = (
            dividend_rows(date_str="18-06-2026", isin="ES0000000022") + dividend_rows()
        )
        path = write_account_xlsx(path=tmp_path / "dividends.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert len(statement.dividends) == EXPECTED_DIVIDENDS
        assert statement.dividends[0].date == date(year=2026, month=6, day=18)
        assert statement.dividends[1].date == date(year=2026, month=7, day=10)

    def test_foreign_currency_dividend_without_a_rate_is_reported_and_skipped(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        A dividend in a foreign currency with no exchange row is
        excluded.

        Nothing in the statement says what it was worth in euros, so
        treating the amount as EUR would misstate the savings base.

        Args:
            tmp_path: Temporary directory unique to the test.
            caplog: Captured log records of the test.

        Returns:
            None.
        """

        path = write_account_xlsx(
            path=tmp_path / "usd_dividend.xlsx", rows=dividend_rows(currency="USD")
        )

        with caplog.at_level(level=logging.WARNING):
            statement = parse_account_xlsx(path=path)

        assert statement.dividends == ()
        assert "USD" in caplog.text
        assert "cambio de divisa" in caplog.text
        assert any(r.levelname == "WARNING" for r in caplog.records)

    def test_foreign_currency_dividend_uses_the_exchange_it_settled_with(
        self,
        tmp_path: Path,
    ) -> None:
        """
        A dividend in a foreign currency is converted by its own
        exchange.

        Degiro settles the payment through a ``Cambio de Divisa`` pair,
        and its two legs state the rate applied. Excluding a payment
        whose rate the statement does carry left real income out of the
        base.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Dividendo",
                currency="USD",
                amount=20.0,
                isin="US0000000011",
                date_str="10-07-2026",
                product="BAZ INC",
            ),
            account_row(
                description="Retención del dividendo",
                currency="USD",
                amount=-3.0,
                isin="US0000000011",
                date_str="10-07-2026",
                product="BAZ INC",
            ),
            # 17 USD credited net, settled as 8.50 EUR, so half a euro
            # per USD.
            account_row(
                description="Retirada Cambio de Divisa",
                currency="USD",
                amount=-17.0,
                isin="US0000000011",
                date_str="10-07-2026",
                product="BAZ INC",
            ),
            account_row(
                description="Ingreso Cambio de Divisa",
                currency="EUR",
                amount=8.5,
                isin="US0000000011",
                date_str="10-07-2026",
                product="BAZ INC",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "usd_with_fx.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert len(statement.dividends) == 1

        dividend = statement.dividends[0]

        assert dividend.gross_eur == Decimal(value="10.00")
        assert dividend.withholding_eur == Decimal(value="1.50")
        # A US issuer withholds abroad, so it is not a payment on
        # account.
        assert dividend.domestic is False

    def test_withholding_origin_comes_from_the_issuer_country(
        self, tmp_path: Path
    ) -> None:
        """
        A Spanish ISIN withholds at home, any other one withholds
        abroad.

        The distinction decides what can be done with the amount:
        subtract it from the quota, or claim the double-taxation
        deduction.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = dividend_rows() + dividend_rows(isin="NL0000000011")
        path = write_account_xlsx(path=tmp_path / "origins.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)
        origins = {dividend.isin: dividend.domestic for dividend in statement.dividends}

        assert origins == {"ES0000000021": True, "NL0000000011": False}

    def test_two_gross_rows_in_one_group_are_added_up(self, tmp_path: Path) -> None:
        """
        A payment split across two gross rows counts in full.

        Reading only the first row declared half the dividend.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Dividendo",
                currency="EUR",
                amount=8.0,
                isin="ES0000000021",
                date_str="10-07-2026",
            ),
            account_row(
                description="Dividendo",
                currency="EUR",
                amount=4.0,
                isin="ES0000000021",
                date_str="10-07-2026",
            ),
        ]
        path = write_account_xlsx(path=tmp_path / "split.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert statement.dividends[0].gross_eur == Decimal(value="12")

    @pytest.mark.parametrize(
        argnames="description",
        argvalues=["Dividendo (ajuste)", "Reparto de dividendo", "Pago de dividendo"],
    )
    def test_dividend_description_variants_are_recognized(
        self, tmp_path: Path, description: str
    ) -> None:
        """
        ``Dividendo (ajuste)``, ``Reparto de dividendo`` and ``Pago de
        dividendo`` are dividends.

        Requiring the exact word ``Dividendo`` dropped them without a
        word, and the report declared no dividend at all.

        Args:
            tmp_path: Temporary directory unique to the test.
            description: Dividend description variant under test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description=description,
                currency="EUR",
                amount=5.0,
                isin="ES0000000021",
                date_str="10-07-2026",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "variant.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert len(statement.dividends) == 1
        assert statement.dividends[0].gross_eur == Decimal(value="5")

    def test_dividend_processing_fee_is_not_read_as_a_dividend(
        self, tmp_path: Path
    ) -> None:
        """
        A fee that names dividends is a fee, not income.

        Matching the word anywhere in the description would have turned
        the charge into a dividend collected.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Comisión de procesamiento de dividendos",
                currency="EUR",
                amount=-1.0,
                isin="ES0000000021",
                date_str="10-07-2026",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "divfee.xlsx", rows=rows)

        statement = parse_account_xlsx(path=path)

        assert statement.dividends == ()

    def test_withholding_alone_is_not_a_dividend(self, tmp_path: Path) -> None:
        """
        A withholding row without its gross dividend yields nothing.

        ``Retención del dividendo`` mentions a dividend but is not one.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        rows = [
            account_row(
                description="Retención del dividendo",
                currency="EUR",
                amount=float(-WITHHELD),
                isin="ES0000000021",
            )
        ]
        path = write_account_xlsx(path=tmp_path / "withholding.xlsx", rows=rows)

        assert parse_account_xlsx(path=path).dividends == ()

    def test_savings_base_adds_gains_and_dividends(self) -> None:
        """
        A positive gains balance simply adds to the dividend income.

        Art. 66 LIRPF applies the progressive scale to the total savings
        base, not to each item separately.

        Returns:
            None.
        """

        result = savings_base_without_history(
            capital_gains=Decimal(value="500"), dividend_income=Decimal(value="100")
        )

        assert result.total == Decimal(value="600")
        assert result.offset_applied == Decimal(value=0)
        assert result.carryforward_losses == Decimal(value=0)

    def test_savings_base_caps_loss_offset_at_25_percent(self) -> None:
        """
        A negative gains balance offsets at most 25% of the dividends.

        The remainder carries forward to the next four years instead of
        reducing this year's base (art. 49.b LIRPF).

        Returns:
            None.
        """

        result = savings_base_without_history(
            capital_gains=Decimal(value="-500"), dividend_income=Decimal(value="100")
        )

        assert result.offset_applied == Decimal(value="25.00")
        assert result.total == Decimal(value="75.00")
        assert result.carryforward_losses == Decimal(value="475.00")

    def test_savings_base_offsets_only_what_the_loss_covers(self) -> None:
        """
        A loss smaller than the 25% ceiling is offset in full.

        Returns:
            None.
        """

        result = savings_base_without_history(
            capital_gains=Decimal(value="-10"), dividend_income=Decimal(value="100")
        )

        assert result.offset_applied == Decimal(value="10")
        assert result.total == Decimal(value="90")
        assert result.carryforward_losses == Decimal(value=0)

    def test_savings_base_without_dividends_carries_the_whole_loss(self) -> None:
        """
        With no dividends to offset, the entire loss carries forward.

        Returns:
            None.
        """

        result = savings_base_without_history(
            capital_gains=Decimal(value="-500"), dividend_income=Decimal(value=0)
        )

        assert result.total == Decimal(value=0)
        assert result.carryforward_losses == Decimal(value="500")

    def test_savings_base_integrates_the_account_interest(self) -> None:
        """
        Credit interest is capital income and adds to the same base.

        Art. 25.2 LIRPF makes it a
        ``rendimiento del capital mobiliario`` just like a dividend, so
        leaving it out understated the base.

        Returns:
            None.
        """

        result = savings_base_without_history(
            capital_gains=Decimal(value="100"),
            dividend_income=Decimal(value="50"),
            interest_income=Decimal(value="10"),
        )

        assert result.interest_income == Decimal(value="10")
        assert result.capital_income == Decimal(value="60")
        assert result.total == Decimal(value="160")

    def test_the_offset_ceiling_counts_interest_as_capital_income(self) -> None:
        """
        The 25% ceiling is measured over dividends plus interest.

        Art. 49 LIRPF caps the offset at a quarter of the positive
        balance of capital income, not of the dividends alone.

        Returns:
            None.
        """

        result = savings_base_without_history(
            capital_gains=Decimal(value="-500"),
            dividend_income=Decimal(value="100"),
            interest_income=Decimal(value="100"),
        )

        assert result.offset_applied == Decimal(value="50.00")
        assert result.total == Decimal(value="150.00")
        assert result.carryforward_losses == Decimal(value="450.00")

    def test_only_spanish_withholdings_are_a_payment_on_account(self) -> None:
        """
        A foreign withholding is not an advance of the Spanish tax.

        Subtracting it from the quota would claim a deduction that
        art. 80 LIRPF caps by the treaty rate and by the average
        effective rate.

        Returns:
            None.
        """

        dividends = [
            DividendIncome(
                date=date(year=2026, month=6, day=18),
                isin="ES0000000022",
                product="ES",
                gross_eur=Decimal(value="100"),
                withholding_eur=Decimal(value="19"),
                domestic=True,
            ),
            DividendIncome(
                date=date(year=2026, month=7, day=10),
                isin="US0000000011",
                product="US",
                gross_eur=Decimal(value="100"),
                withholding_eur=Decimal(value="15"),
                domestic=False,
            ),
        ]

        assert domestic_withholdings(dividends=dividends) == Decimal(value="19")
        assert foreign_withholdings(dividends=dividends) == Decimal(value="15")

    def test_dividend_totals(self) -> None:
        """
        Gross income and withholdings are summed independently.

        Returns:
            None.
        """

        dividends = [
            DividendIncome(
                date=date(year=2026, month=6, day=18),
                isin="A",
                product="A",
                gross_eur=Decimal(value="15.00"),
                withholding_eur=Decimal(value="2.85"),
            ),
            DividendIncome(
                date=date(year=2026, month=7, day=10),
                isin="B",
                product="B",
                gross_eur=GROSS,
                withholding_eur=WITHHELD,
            ),
        ]

        assert total_dividend_income(dividends=dividends) == Decimal(value="27.00")
        assert domestic_withholdings(dividends=dividends) == Decimal(value="5.13")


def dividend_rows(
    *,
    currency: str = "EUR",
    date_str: str = "10-07-2026",
    isin: str = "ES0000000021",
) -> list[list[object]]:
    """
    Build a dividend payment with its withholding.

    Degiro assigns no Order ID to dividends, so both rows share the
    ``(date, time, ISIN)`` fallback grouping key.

    Args:
        currency: Currency of the gross dividend row.
        date_str: Payment date in ``dd-mm-yyyy`` format.
        isin: ISIN of the paying instrument.

    Returns:
        Account-statement rows for the payment.
    """

    return [
        account_row(
            description="Retención del dividendo",
            currency="EUR",
            amount=float(-WITHHELD),
            isin=isin,
            date_str=date_str,
            product="FOO SA",
        ),
        account_row(
            description="Dividendo",
            currency=currency,
            amount=float(GROSS),
            isin=isin,
            date_str=date_str,
            product="FOO SA",
        ),
    ]


def savings_base_without_history(
    capital_gains: Decimal, dividend_income: Decimal, interest_income: Decimal = ZERO
) -> SavingsBase:
    """
    Integrate one exercise with no negative balances from earlier years.

    Args:
        capital_gains: Balance of capital gains and losses of the year.
        dividend_income: Gross dividends of the year.
        interest_income: Credit interest of the year.

    Returns:
        The savings base of the 2026 exercise.
    """

    savings, _ = integrate_savings_base(
        year=2026,
        capital_gains=capital_gains,
        dividend_income=dividend_income,
        interest_income=interest_income,
    )

    return savings
