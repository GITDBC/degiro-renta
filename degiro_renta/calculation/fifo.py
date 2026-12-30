"""
FIFO matching of the sales to the lots they consume, which gives the
acquisition cost and the gain or loss of each sale.
"""

# Standard libraries
from collections import defaultdict, deque
from collections.abc import Sequence
from datetime import date
from decimal import Decimal

# Own modules
from degiro_renta.constants.money import ZERO
from degiro_renta.domain.money import to_cents
from degiro_renta.domain.operations import (
    AcquisitionMatch,
    Lot,
    Operation,
    OperationType,
    Sale,
)


def consume_lots(
    lots_queue: deque[Lot], quantity: int, unit_transfer_value: Decimal, label: str
) -> tuple[list[AcquisitionMatch], Decimal]:
    """
    Take units FIFO from the queue and group them by acquisition date.

    Several consecutive lots may share an acquisition date when the day
    had more than one execution; they are merged so the declaration
    needs a single line per date.

    Args:
        lots_queue: Pending lots of the ISIN, oldest first.
        quantity: Units to consume.
        unit_transfer_value: Transfer value per unit, net of the sale
            fee.
        label: Human readable sale reference used in error messages.

    Returns:
        Tuple containing:
            - Matches per acquisition date, in FIFO order, rounded to
              the cent for display.
            - Exact unrounded acquisition cost of the whole sale, so
              the sale total does not accumulate the per-line rounding.

    Raises:
        ValueError: If the queue does not hold enough units.
    """

    quantities: dict[date, int] = {}
    costs: dict[date, Decimal] = defaultdict(Decimal)
    remaining = quantity

    while remaining > 0:
        if not lots_queue:
            error_message = (
                f"Faltan lotes de compra para casar la venta de {label}. El "
                f"extracto no cubre las adquisiciones anteriores. Exporta el "
                f"Estado de cuenta desde la apertura de la cuenta, no solo el "
                f"ejercicio, porque el FIFO necesita todas las compras previas."
            )
            raise ValueError(error_message)

        lot = lots_queue[0]
        used = min(remaining, lot.quantity)
        quantities[lot.date] = quantities.get(lot.date, 0) + used
        costs[lot.date] += Decimal(value=used) * lot.unit_cost
        lot.quantity -= used
        remaining -= used

        if lot.quantity == 0:
            lots_queue.popleft()

    matches = [
        AcquisitionMatch(
            acquisition_date=acquisition_date,
            quantity=used_quantity,
            acquisition_cost=to_cents(value=costs[acquisition_date]),
            transfer_value=to_cents(value=unit_transfer_value * used_quantity),
        )
        for acquisition_date, used_quantity in quantities.items()
    ]

    return matches, sum(costs.values(), start=ZERO)


def calculate_fifo(
    operations: Sequence[Operation],
) -> tuple[list[Sale], dict[str, deque[Lot]]]:
    """
    Consume lots FIFO per ISIN and match sales to their cost.

    Homogeneous securities are transmitted in the order they were
    acquired (art. 37.2 LIRPF). Purchase fees add to the cost (art.
    35.1.b) and sale fees subtract from the transfer value (art. 35.2).

    Args:
        operations: Normalized operations of the statement, oldest
            first.

    Returns:
        Tuple containing:
            - Sales matched to their lots, with their gain or loss.
            - Pending lots per ISIN, oldest first (open portfolio).

    Raises:
        ValueError: If an operation has zero quantity or if a sale
            does not have enough lots to consume.
    """

    lots: dict[str, deque[Lot]] = defaultdict(deque)

    sales: list[Sale] = []
    for operation in operations:
        if operation.quantity == 0:
            # A zero quantity would divide by zero when computing the
            # unit cost of a buy or the unit transfer value of a sale,
            # so reject it explicitly instead of raising a cryptic
            # ZeroDivisionError.
            error_message = (
                f"Operación con cantidad cero en {operation.date} "
                f"{operation.isin}. No se puede repartir su coste entre cero "
                f"títulos. Revisa esa fila del extracto."
            )
            raise ValueError(error_message)

        if operation.operation_type == OperationType.BUY:
            total_cost = abs(operation.amount_eur) + abs(operation.fee_eur)

            lots[operation.isin].append(
                Lot(
                    quantity=operation.quantity,
                    unit_cost=total_cost / operation.quantity,
                    date=operation.date,
                )
            )

            continue

        transfer_value = operation.amount_eur - abs(operation.fee_eur)
        # The tax declaration needs one line per acquisition date, so
        # the per-date detail from consume_lots is kept rather than
        # collapsed into a single cost.
        matches, acquisition_cost = consume_lots(
            lots_queue=lots[operation.isin],
            quantity=operation.quantity,
            unit_transfer_value=transfer_value / operation.quantity,
            label=f"{operation.date} {operation.isin}",
        )

        sales.append(
            Sale(
                date=operation.date,
                isin=operation.isin,
                product=operation.product,
                quantity=operation.quantity,
                acquisition_cost=to_cents(value=acquisition_cost),
                transfer_value=to_cents(value=transfer_value),
                # The return derives the result from the two values it
                # declares in cents, so the gain is their difference.
                gain_loss=to_cents(value=transfer_value)
                - to_cents(value=acquisition_cost),
                matches=tuple(matches),
            )
        )

    return sales, lots
