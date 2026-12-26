"""
Column indices of the Degiro ``Estado de cuenta`` XLSX export.

The columns are 0 Fecha, 1 Hora, 2 Fecha valor, 3 Producto, 4 ISIN,
5 Descripción, 6 Tipo, 7 Variación (currency), 8 Variación (amount),
9 Saldo (currency), 10 Saldo (amount) and 11 ID Orden. The
``Variación`` header label sits over the currency column (7); the
signed amount is the following unlabeled column (8).

Attributes:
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
"""

# Standard libraries
from typing import Final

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
