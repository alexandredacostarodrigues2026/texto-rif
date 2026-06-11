from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ParserResult:
    banco: str
    arquivo: str
    dados: dict[str, Any]
    inconsistencias: list[str] = field(default_factory=list)


class BancoParser(ABC):
    banco: str

    @abstractmethod
    def identificar(self, path: Path, text: str) -> bool:
        """Return true when this parser can process the document."""

    @abstractmethod
    def extrair(self, path: Path, text: str) -> ParserResult:
        """Extract structured data from a document."""

    def validar(self, result: ParserResult) -> list[str]:
        inconsistencias: list[str] = []
        comunicacao = result.dados.get("comunicacao", {})
        if not comunicacao.get("rif"):
            inconsistencias.append("RIF nao identificado")
        if comunicacao.get("indexador") is None:
            inconsistencias.append("Indexador nao identificado")
        if not result.dados.get("titular"):
            inconsistencias.append("Titular nao identificado")
        return inconsistencias
