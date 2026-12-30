"""
Public interface of the package, which reads a Degiro statement and
computes the IRPF savings base of an exercise.

Attributes:
    __version__: Installed version of the package.
"""

# Standard libraries
import importlib.metadata
from typing import Final

# Own modules
from degiro_renta.calculation.fifo import calculate_fifo
from degiro_renta.calculation.report_data import build_report_data
from degiro_renta.parsing import parse_account_xlsx
from degiro_renta.reporting import print_report

__version__: Final[str] = importlib.metadata.version(distribution_name="degiro_renta")

__all__: list[str] = [
    "__version__",
    "build_report_data",
    "calculate_fifo",
    "parse_account_xlsx",
    "print_report",
]
