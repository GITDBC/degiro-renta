"""
Classification of each Degiro statement row by what its description
means, with the patterns of ``constants.statement``.
"""

# Own modules
from degiro_renta.constants.statement import (
    DESCRIPTION_KINDS,
    DIVIDEND_PREFIXES,
    OPERATION_PREFIX_REGEX,
    SWEEP_DESCRIPTION,
    SWEEP_MIRROR_DESCRIPTION,
    TRANSACTION_COST_PREFIX,
    WITHHOLDING_DESCRIPTIONS,
)
from degiro_renta.domain.statement import StatementRowKind


def is_withholding_row(description: str) -> bool:
    """
    Report whether a description is the tax withheld on a dividend.

    Args:
        description: Statement description to test.

    Returns:
        True when the row is a withholding, or a refund of one.
    """

    return any(key in description for key in WITHHOLDING_DESCRIPTIONS)


def is_transaction_cost_row(description: str) -> bool:
    """
    Report whether a description is the transaction cost of an order.

    Args:
        description: Statement description to test.

    Returns:
        True when the row charges the broker's own cost of the order and
        not a tax or another fee.
    """

    return description.startswith(TRANSACTION_COST_PREFIX)


def is_sweep_row(description: str) -> bool:
    """
    Report whether a description is one of the two rows of a cash sweep.

    The sweep moves cash between two accounts of the client, so the cash
    he holds does not change. One row of the pair states a passing
    balance that the other one undoes, and which of the two it is varies
    from pair to pair, so neither tells the cash at that moment.

    Args:
        description: Statement description to test.

    Returns:
        True when the row moves cash between the two accounts.
    """

    return SWEEP_DESCRIPTION in description or SWEEP_MIRROR_DESCRIPTION in description


def is_dividend_row(description: str) -> bool:
    """
    Report whether a description opens a gross dividend row.

    Args:
        description: Statement description to test.

    Returns:
        True when the row is a gross dividend and not its withholding.
    """

    if is_withholding_row(description=description):
        return False

    return description.startswith(DIVIDEND_PREFIXES)


def classify_description(description: str) -> StatementRowKind:
    """
    Decide what a statement row means from its description.

    Every row gets a kind, so a description this parser does not know
    ends up as ``UNKNOWN`` and can be reported. The order of the checks
    matters. A withholding mentions a dividend, a dividend processing
    fee mentions dividends, and both legs of a currency exchange are
    worded like a deposit and a withdrawal.

    Args:
        description: Statement description to classify.

    Returns:
        The kind the row belongs to.
    """

    if OPERATION_PREFIX_REGEX.match(string=description):
        return StatementRowKind.OPERATION

    # Checked before the keyword table because a gross dividend row is
    # recognized by how it opens, not by a fragment, and that is what
    # keeps a dividend processing fee from being read as a dividend.
    if is_dividend_row(description=description):
        return StatementRowKind.DIVIDEND

    for keywords, kind in DESCRIPTION_KINDS:
        if any(keyword in description for keyword in keywords):
            return kind

    return StatementRowKind.UNKNOWN
