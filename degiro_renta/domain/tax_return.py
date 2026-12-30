"""
Blocks of the section F2 of the return and the boxes each one is
declared with.
"""

# Standard libraries
from dataclasses import dataclass
from enum import StrEnum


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
class BlockBoxes:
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
