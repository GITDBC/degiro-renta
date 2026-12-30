"""
Boxes of the model 100 the report shows, which change with every model
published.

Attributes:
    BOX_MODEL_YEAR: Exercise of the model 100 whose box numbers the
        report shows, approved by the Orden HAC/277/2026, of 25 March
        (BOE-A-2026-7041), the last model published.
    BOX_MODEL_SOURCE: Model the box numbers of the report come from,
        with the order that approves it.
    BOX_MODEL_NOTE: Note that names the model the box numbers of the
        report come from.
    BLOCK_BOXES: Boxes of each block of the section F2 in that model.
    DEBT_INCOME_BOX: Box of the section B in that model, and its label,
        that adds up the results of the financial assets transmitted.
"""

# Standard libraries
from typing import Final

# Own modules
from degiro_renta.domain.tax_return import BlockBoxes, ReturnBlock

# Model
BOX_MODEL_YEAR: Final[int] = 2025
BOX_MODEL_SOURCE: Final[str] = f"modelo 100 de {BOX_MODEL_YEAR} (Orden HAC/277/2026)"
BOX_MODEL_NOTE: Final[str] = f"Casillas del {BOX_MODEL_SOURCE}."

# Section F2, gains and losses from transmissions
BLOCK_BOXES: Final[dict[ReturnBlock, BlockBoxes]] = {
    ReturnBlock.SHARES: BlockBoxes(
        kind="Acciones",
        title="Acciones admitidas a negociación",
        span="0326 a 0340",
        fund_id=None,
        name=("0327", "Entidad emisora"),
        transfer=("0328", "Importe global de las transmisiones"),
        acquisition=("0331", "Valor de adquisición global"),
        gain=("0332", "Ganancias patrimoniales"),
        loss=("0337", "Pérdidas patrimoniales. Importe obtenido"),
        computable=("0338", "Pérdidas patrimoniales. Importe computable"),
        gains_total=("0339", "Suma de ganancias patrimoniales"),
        losses_total=("0340", "Suma de pérdidas patrimoniales"),
    ),
    ReturnBlock.LISTED_FUNDS: BlockBoxes(
        kind="ETF",
        title="Fondos cotizados (ETF) e IIC extranjeras análogas",
        span="2224 a 2236",
        fund_id=("2225", "NIF de la sociedad o fondo"),
        name=("2226", "Denominación de los valores"),
        transfer=("2227", "Importe global de las transmisiones"),
        acquisition=("2229", "Importe global de las adquisiciones"),
        gain=("2230", "Ganancias patrimoniales"),
        loss=("2233", "Pérdidas patrimoniales"),
        computable=("2234", "Pérdidas patrimoniales imputables"),
        gains_total=("2235", "Suma de ganancias patrimoniales"),
        losses_total=("2236", "Suma de pérdidas patrimoniales"),
    ),
    ReturnBlock.SOCIMI: BlockBoxes(
        kind="SOCIMI",
        title="SOCIMI",
        span="0310 a 0325",
        fund_id=("0311", "NIF de la sociedad"),
        name=None,
        transfer=("0312", "Importe global de las transmisiones"),
        acquisition=("0315", "Importe global de las adquisiciones"),
        gain=("0316", "Ganancias patrimoniales"),
        loss=("0321", "Pérdidas patrimoniales"),
        computable=("0322", "Pérdidas patrimoniales imputables"),
        gains_total=("0324", "Suma de ganancias patrimoniales"),
        losses_total=("0325", "Suma de pérdidas patrimoniales"),
    ),
}

# Section B, capital income
DEBT_INCOME_BOX: Final[tuple[str, str]] = (
    "0031",
    "Rendimientos procedentes de la transmisión, amortización o reembolso de "
    "otros activos financieros",
)
