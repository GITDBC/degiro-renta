"""
Tests of the partial executions of a foreign-currency order, each one
settled through its own currency exchange.

Attributes:
    EXPECTED_EXECUTIONS: Executions the partial order is split into.
    FIRST_QUANTITY: Units of the first execution.
    SECOND_QUANTITY: Units of the second execution.
    TOTAL_QUANTITY: Units of the whole order.
    FIRST_LEG: EUR leg of the first currency exchange of the order.
    SECOND_LEG: EUR leg of the second currency exchange of the order.
"""

# Standard libraries
from decimal import Decimal
from pathlib import Path
from typing import Final

# Own modules
from degiro_renta import parse_account_xlsx
from tests.conftest import account_row, write_account_xlsx

EXPECTED_EXECUTIONS: Final[int] = 2
FIRST_QUANTITY: Final[int] = 30
SECOND_QUANTITY: Final[int] = 10
TOTAL_QUANTITY: Final[int] = 40

FIRST_LEG: Final[Decimal] = Decimal(value="-300")
SECOND_LEG: Final[Decimal] = Decimal(value="-100")


class TestPartialFxExecutions:
    """
    Tests of the euro consideration of a foreign-currency order
    filled in several executions, each with its own exchange.
    """

    def test_every_fx_leg_of_a_partial_order_is_counted(self, tmp_path: Path) -> None:
        """
        All EUR exchange legs of a multi-tranche order are added up.

        Taking only the first leg understated the consideration of
        foreign orders filled in several executions.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        path = write_account_xlsx(
            path=tmp_path / "partial_fx.xlsx", rows=partial_usd_order_rows()
        )

        ops = parse_account_xlsx(path=path).operations

        assert len(ops) == EXPECTED_EXECUTIONS

        total_amount = sum(operation.amount_eur for operation in ops)

        assert total_amount == FIRST_LEG + SECOND_LEG

    def test_partial_fx_amounts_are_prorated_by_quantity(self, tmp_path: Path) -> None:
        """
        The pooled EUR consideration and the fee are split by share
        quantity.

        Args:
            tmp_path: Temporary directory unique to the test.

        Returns:
            None.
        """

        path = write_account_xlsx(
            path=tmp_path / "partial_fx.xlsx", rows=partial_usd_order_rows()
        )

        by_quantity = {
            operation.quantity: operation
            for operation in parse_account_xlsx(path=path).operations
        }

        expected_first = (
            (FIRST_LEG + SECOND_LEG) * Decimal(value=FIRST_QUANTITY) / TOTAL_QUANTITY
        )
        expected_second = (
            (FIRST_LEG + SECOND_LEG) * Decimal(value=SECOND_QUANTITY) / TOTAL_QUANTITY
        )

        assert by_quantity[FIRST_QUANTITY].amount_eur == expected_first
        assert by_quantity[SECOND_QUANTITY].amount_eur == expected_second
        assert by_quantity[FIRST_QUANTITY].fee_eur == Decimal(value=-2) * Decimal(
            value="0.75"
        )


def partial_usd_order_rows() -> list[list[object]]:
    """
    Build a USD order filled in two tranches, each with its own FX pair.

    Degiro emits one ``Cambio de Divisa`` pair per execution, so the
    order carries two EUR legs that must both be counted.

    Returns:
        Account-statement rows of the order.
    """

    return [
        account_row(
            description="Retirada Cambio de Divisa",
            currency="EUR",
            amount=float(FIRST_LEG),
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
        account_row(
            description="Ingreso Cambio de Divisa",
            currency="USD",
            amount=330.0,
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
        account_row(
            description="Retirada Cambio de Divisa",
            currency="EUR",
            amount=float(SECOND_LEG),
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
        account_row(
            description="Ingreso Cambio de Divisa",
            currency="USD",
            amount=110.0,
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
        account_row(
            description="Costes de transacción y/o externos de DEGIRO",
            currency="EUR",
            amount=-2.0,
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
        account_row(
            description="Compra 30 Baz Inc@11 USD (CA0000000011)",
            currency="USD",
            amount=-330.0,
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
        account_row(
            description="Compra 10 Baz Inc@11 USD (CA0000000011)",
            currency="USD",
            amount=-110.0,
            isin="CA0000000011",
            order_id="ORDER-FX",
        ),
    ]
