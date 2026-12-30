"""
Monetary constants shared by every fiscal figure.

Attributes:
    EUR: Currency every fiscal figure of the report is expressed in.
    ZERO: Zero amount, the start value of every sum of money.
    CENT: One cent, the precision amounts are rounded to.
"""

# Standard libraries
from decimal import Decimal
from typing import Final

EUR: Final[str] = "EUR"
ZERO: Final[Decimal] = Decimal(value=0)
CENT: Final[Decimal] = Decimal(value="0.01")
