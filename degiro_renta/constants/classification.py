"""
Fiscal classifications that the statement itself cannot tell.

Attributes:
    DEBT_SECURITY_ISINS: Listed securities whose legal form is debt
        rather than equity, so the result of transmitting them is
        capital income of art. 25.2.b LIRPF instead of a capital gain.
        Art. 91.1 RIRPF makes financial assets the "valores negociables
        representativos de la captación y utilización de capitales
        ajenos". An ISIN prefix cannot tell them apart, so they are
        listed one by one with the document that supports it.
        XS2940466316 (iShares Bitcoin ETP) is listed because its KID
        describes it as "secured debt securities", not units of a
        collective investment scheme. The DGT classified an analogous
        ETC (secured debt security issued by a special purpose
        vehicle) as art. 25.2.b capital income in V0267-25. No ruling
        on this ISIN has been found, so the criterion rests on the KID,
        the regulation and that analogy.
    FUND_NAME_PATTERN: Words of the product name that mark a listed
        fund (ETF). The statement does not say what a product is, and
        every fund of the statement carries one of them in its name.
    SOCIMI_NAME_PATTERN: Word of the product name that marks a listed
        real estate investment company (SOCIMI), which the company
        carries in its name.
    SPANISH_ISIN_PREFIX: Country prefix of the ISINs whose withholding
        is Spanish, and therefore a payment on account instead of a
        foreign tax.
"""

# Standard libraries
import re
from typing import Final

# Financial assets
DEBT_SECURITY_ISINS: Final[frozenset[str]] = frozenset({"XS2940466316"})

# Blocks of the return
FUND_NAME_PATTERN: Final[re.Pattern[str]] = re.compile(
    pattern=r"\b(UCITS|ETF)\b", flags=re.IGNORECASE
)
SOCIMI_NAME_PATTERN: Final[re.Pattern[str]] = re.compile(
    pattern=r"\bSOCIMI\b", flags=re.IGNORECASE
)

# Withholdings
SPANISH_ISIN_PREFIX: Final[str] = "ES"
