from pathlib import Path

from app.parsers.banco_brasil import BancoBrasilParser
from app.parsers.base import BancoParser


PARSERS: list[BancoParser] = [
    BancoBrasilParser(),
]


def identify_parser(path: Path, text: str) -> BancoParser | None:
    for parser in PARSERS:
        if parser.identificar(path, text):
            return parser
    return None
