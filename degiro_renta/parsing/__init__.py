"""
Parsing of the Degiro account statement into the domain model.
"""

# Own modules
from degiro_renta.parsing.account_parser import parse_account_xlsx

__all__: list[str] = ["parse_account_xlsx"]
