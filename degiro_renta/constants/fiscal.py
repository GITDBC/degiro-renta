"""
Parameters set by the tax law, which change when the law does: the
savings scale, the integration of the savings base, the two-month rule,
the double-taxation deduction and the limits of the modelo 720.

Attributes:
    SavingsScale: Upper bound of each bracket, ``None`` for the last
        one, and its rate.
    SAVINGS_SCALE: Savings scale in force since 2025 (Ley 7/2024), the
        state scale plus the autonomic one, both fixed by state law
        (arts. 66 and 76 LIRPF) for every region of the common regime.
        The personal and family minimum (art. 56) is not applied, so
        the quota is an estimate.
    OFFSET_LIMIT_RATE: Share of the positive balance of one block of
        the savings base that the negative balance of the other block
        may offset (art. 49 LIRPF).
    CARRYFORWARD_YEARS: Exercises that follow the one in which a
        negative balance arose and in which it may still be offset
        (art. 49 LIRPF).
    WINDOW_MONTHS: Months before and after a transmission in which
        acquiring homogeneous listed securities defers the loss (art.
        33.5.f LIRPF), and the same window for financial assets (art.
        25.2.b LIRPF). Everything a Degiro statement holds is admitted
        to trading.
    VERIFIED_TREATY_CAPS: Maximum withholding on ordinary portfolio
        dividends that the treaty allows the source country to keep,
        keyed by the ISIN country prefix. The US rate is the general
        15% of the Spain-US treaty as amended in force since 27
        November 2019, per the AEAT treaty table. Its exceptions
        (dividends between companies, exempt cases) are not modelled,
        and the cap applies to dividends only, not to any other US
        income.
    DEFAULT_TREATY_CAP: Cap applied to a country missing from
        ``VERIFIED_TREATY_CAPS``. It is the usual rate on portfolio
        dividends of the Spanish treaties, not verified for the country
        in question, so the report names every country it was used
        for.
    RATE_QUANTIZE: Percentage places the average effective rate is
        expressed with (manual 2025, chapter 18: "se expresará con dos
        decimales"). The worked example of the manual truncates the
        rate (17.1088 gives 17,10 %), so it is cut, not rounded.
    MODEL_720_THRESHOLD: Value a block of assets held abroad has to
        exceed for the modelo 720 to be filed. It applies to the
        balances of the accounts, on 31 December and on average over
        the last quarter (art. 42 bis.4.e RGGI), and to the securities,
        collective investment schemes and insurances taken together
        (art. 42 ter.4.c RGGI), both in RD 1065/2007. The Orden
        HAP/72/2013 refers to them without repeating the limit.
    MODEL_720_NOTICE_RATIO: Share of that limit from which the report
        mentions the modelo 720. The statement knows what the positions
        cost, not what they are worth on 31 December, so it warns well
        before the cost reaches the limit.
    MODEL_720_INCREASE: Increase of the value of a block since the last
        modelo 720 filed above which it has to be filed again (arts. 42
        bis.5 and 42 ter.5 RGGI).
"""

# Standard libraries
from decimal import Decimal
from typing import Final

# Savings scale
type SavingsScale = tuple[tuple[Decimal | None, Decimal], ...]
SAVINGS_SCALE: Final[SavingsScale] = (
    (Decimal(value="6000"), Decimal(value="0.19")),
    (Decimal(value="50000"), Decimal(value="0.21")),
    (Decimal(value="200000"), Decimal(value="0.23")),
    (Decimal(value="300000"), Decimal(value="0.27")),
    (None, Decimal(value="0.30")),
)

# Integration of the savings base
OFFSET_LIMIT_RATE: Final[Decimal] = Decimal(value="0.25")
CARRYFORWARD_YEARS: Final[int] = 4

# Two-month rule
WINDOW_MONTHS: Final[int] = 2

# Double-taxation deduction
VERIFIED_TREATY_CAPS: Final[dict[str, Decimal]] = {"US": Decimal(value="0.15")}
DEFAULT_TREATY_CAP: Final[Decimal] = Decimal(value="0.15")
RATE_QUANTIZE: Final[Decimal] = Decimal(value="0.01")

# Modelo 720
MODEL_720_THRESHOLD: Final[Decimal] = Decimal(value=50_000)
MODEL_720_NOTICE_RATIO: Final[Decimal] = Decimal(value="0.5")
MODEL_720_INCREASE: Final[Decimal] = Decimal(value=20_000)
