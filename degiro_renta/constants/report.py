"""
Names, headings and styles of the output of the tool: the logger the
notices are collected from, the categories they are listed under and
the layout of the report.

Attributes:
    PACKAGE_LOGGER: Name of the logger every module of the package
        logs under.
    STATEMENT_CATEGORY: Heading the warnings about the statement are
        listed under.
    OTHER_INCOME_CATEGORY: Heading the note about the amounts credited
        is listed under.
    WASH_SALE_CATEGORY: Heading of the rule, for its section and for
        the notes about it.
    MODEL_720_CATEGORY: Heading the notes about the assets held abroad
        are listed under.
    BULLET_INDENT: Spaces the bullets are indented by.
    TRANSMISSION_STYLE: Style of the row that stands for the
        transmission of a sale. It is a bold background, so the text
        keeps its colors.
"""

# Standard libraries
from typing import Final

# Notices
PACKAGE_LOGGER: Final[str] = "degiro_renta"
STATEMENT_CATEGORY: Final[str] = "Extracto"
OTHER_INCOME_CATEGORY: Final[str] = "Otros importes abonados"
WASH_SALE_CATEGORY: Final[str] = "Regla de los dos meses (arts. 33.5.f y 25.2.b LIRPF)"
MODEL_720_CATEGORY: Final[str] = "Modelo 720"

# Layout
BULLET_INDENT: Final[int] = 2
TRANSMISSION_STYLE: Final[str] = "bold on grey23"
