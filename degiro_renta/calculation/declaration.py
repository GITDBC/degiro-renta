"""
Entries of the sales in the tax return. The return asks, for each
issuer, the global amount of the transmissions of the exercise and the
global acquisition value of the securities transmitted, in the block of
listed shares, of listed funds or of collective investment schemes and
SOCIMI (AEAT, help of the model 100 of 2025, section F2).

Attributes:
    FUND_NAME_PATTERN: Words of the product name that mark a listed
        fund (ETF). The statement does not say what a product is, and
        every fund of the statement carries one of them in its name.
    SOCIMI_NAME_PATTERN: Word of the product name that marks a listed
        real estate investment company (SOCIMI), which the company
        carries in its name.
"""

# Standard libraries
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Final

# Own modules
from degiro_renta.domain.money import ZERO, percentage_of
from degiro_renta.domain.operations import Sale
from degiro_renta.domain.wash_sale import WashSaleDeferral

FUND_NAME_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b(UCITS|ETF)\b", re.IGNORECASE
)

SOCIMI_NAME_PATTERN: Final[re.Pattern[str]] = re.compile(r"\bSOCIMI\b", re.IGNORECASE)


class ReturnBlock(StrEnum):
    """
    Block of the section F2 of the return a sale is declared in.

    Attributes:
        SHARES: Shares admitted to trading on a regulated market.
        LISTED_FUNDS: Listed funds and the foreign collective
            investment schemes analogous to them (art. 75.3.j RIRPF),
            the ETFs, whose gains bear no withholding.
        SOCIMI: Shares of a SOCIMI, which the model 100 declares in
            the block of the collective investment schemes, not in the
            one of the shares (Orden HAC/277/2026).
    """

    SHARES = "shares"
    LISTED_FUNDS = "listed_funds"
    SOCIMI = "socimi"


@dataclass(frozen=True, kw_only=True)
class ReturnEntry:
    """
    One entry of the return, which adds up the sales of one issuer that
    are declared the same way.

    Attributes:
        block: Block of the section F2 the entry belongs to.
        isin: ISIN identifier of the instrument.
        name: Name of the issuer or fund, as the statement writes it.
        sales: Sales the entry adds up, in chronological order.
        transfer_value: Global amount of the transmissions, in EUR.
        acquisition_cost: Global acquisition value of the securities
            transmitted, in EUR.
        deferred_eur: Part of the loss deferred by the two-month rule,
            as a negative amount, or zero.
    """

    block: ReturnBlock
    isin: str
    name: str
    sales: tuple[Sale, ...]
    transfer_value: Decimal
    acquisition_cost: Decimal
    deferred_eur: Decimal = ZERO

    @property
    def result(self) -> Decimal:
        """
        Compute the gain or loss the return derives from the two global
        amounts.

        Returns:
            Transfer value minus acquisition value, in EUR.
        """

        return self.transfer_value - self.acquisition_cost

    @property
    def result_pct(self) -> Decimal | None:
        """
        Compute the gain or loss as a percentage of the acquisition
        value, which the return does not ask for but tells how the
        sales went.

        Returns:
            The percentage to two decimals, or ``None`` when the
            acquisition value is zero.
        """

        return percentage_of(self.result, self.acquisition_cost)

    @property
    def computable_loss(self) -> Decimal:
        """
        Compute the part of the loss that integrates in the exercise,
        which is the loss minus the part the two-month rule defers.

        Returns:
            The computable loss as a negative amount, or zero for a
            gain.
        """

        if self.result >= 0:
            return ZERO

        return self.result - self.deferred_eur

    @property
    def repurchased(self) -> bool:
        """
        Tell whether the entry carries a loss deferred by a repurchase
        of homogeneous securities, which the return asks to mark.

        Returns:
            ``True`` when part of the loss is deferred.
        """

        return self.deferred_eur != 0


def classify_block(product: str) -> ReturnBlock:
    """
    Choose the block of the return of a product by its name.

    Args:
        product: Product name, as the statement writes it.

    Returns:
        ``LISTED_FUNDS`` for a fund, ``SOCIMI`` for a SOCIMI and
        ``SHARES`` otherwise.
    """

    if FUND_NAME_PATTERN.search(product):
        return ReturnBlock.LISTED_FUNDS

    if SOCIMI_NAME_PATTERN.search(product):
        return ReturnBlock.SOCIMI

    return ReturnBlock.SHARES


def _deferred_by_sale(
    deferrals: Sequence[WashSaleDeferral],
) -> dict[tuple[str, date], Decimal]:
    """
    Add up the deferred losses by ISIN and transmission date, which is
    how a deferral names its sale.

    Args:
        deferrals: Losses deferred in the exercise.

    Returns:
        Deferred amount per ``(ISIN, transfer date)``, negative.
    """

    deferred: dict[tuple[str, date], Decimal] = {}

    for item in deferrals:
        key = (item.isin, item.transfer_date)
        deferred[key] = deferred.get(key, ZERO) + item.deferred_eur

    return deferred


def build_return_entries(
    sales: Sequence[Sale], deferrals: Sequence[WashSaleDeferral] = ()
) -> tuple[ReturnEntry, ...]:
    """
    Group the sales of the exercise into the entries of the return. The
    sales of one issuer go into one entry with their global amounts. A
    sale with a deferred loss goes into an entry of its own for that
    issuer, because the return marks the repurchase per entry.

    Args:
        sales: Sales of the exercise matched by FIFO, in chronological
            order.
        deferrals: Losses of the exercise deferred by the two-month
            rule.

    Returns:
        Entries block by block, in the order of ``ReturnBlock``, each
        block in alphabetical order of the name.
    """

    deferred = _deferred_by_sale(deferrals)
    grouped: dict[tuple[ReturnBlock, str, bool], list[tuple[Sale, Decimal]]] = {}

    for sale in sales:
        part = deferred.get((sale.isin, sale.date), ZERO)
        key = (classify_block(sale.product), sale.isin, part != 0)
        grouped.setdefault(key, []).append((sale, part))

    entries = [
        ReturnEntry(
            block=block,
            isin=isin,
            name=items[0][0].product,
            sales=tuple(sale for sale, _ in items),
            transfer_value=sum((sale.transfer_value for sale, _ in items), ZERO),
            acquisition_cost=sum((sale.acquisition_cost for sale, _ in items), ZERO),
            deferred_eur=sum((part for _, part in items), ZERO),
        )
        for (block, isin, _), items in grouped.items()
    ]
    order = list(ReturnBlock)

    return tuple(
        sorted(
            entries,
            key=lambda entry: (
                order.index(entry.block),
                entry.name.lower(),
                entry.repurchased,
            ),
        )
    )
