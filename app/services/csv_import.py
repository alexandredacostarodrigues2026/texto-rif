import csv
import re
import unicodedata
from pathlib import Path
from typing import Any


def read_semicolon_csv(path: Path) -> list[dict[str, str]]:
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with path.open("r", encoding=encoding, newline="") as file:
                sample = file.read(4096)
                file.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=";,")
                except csv.Error:
                    dialect = csv.excel()
                    dialect.delimiter = ";"
                return [dict(row) for row in csv.DictReader(file, dialect=dialect)]
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("csv", b"", 0, 1, f"Nao foi possivel decodificar {path}")


def load_rif_csvs(envolvidos_path: Path, ocorrencias_path: Path) -> dict[str, Any]:
    return {
        "envolvidos_csv": read_semicolon_csv(envolvidos_path),
        "ocorrencias_csv": read_semicolon_csv(ocorrencias_path),
    }


def rows_by_indexador(rows: list[dict[str, str]]) -> dict[int, list[dict[str, str]]]:
    grouped: dict[int, list[dict[str, str]]] = {}
    for row in rows:
        indexador = get_indexador(row)
        if indexador is not None:
            grouped.setdefault(indexador, []).append(row)
    return grouped


def normalize_key(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", ascii_value.lower())


def get_value(row: dict[str, str], *candidates: str) -> str:
    normalized = {normalize_key(key): value for key, value in row.items()}
    for candidate in candidates:
        value = normalized.get(normalize_key(candidate))
        if value is not None:
            return value.strip()
    return ""


def get_indexador(row: dict[str, str]) -> int | None:
    raw = get_value(row, "Indexador")
    digits = re.sub(r"\D", "", raw)
    return int(digits) if digits else None


def get_segmento(row: dict[str, str]) -> str:
    return get_value(row, "CodigoSegmento", "Código Segmento", "Codigo Segmento")


def get_rif_from_filename(path: Path) -> str:
    match = re.search(r"RIF[_\s-]*(\d+)", path.name, re.IGNORECASE)
    return match.group(1) if match else "sem_rif"


def filter_master_comunicacoes(rows: list[dict[str, str]], codigo_segmento: str = "41") -> list[dict[str, str]]:
    return [row for row in rows if get_segmento(row) == codigo_segmento]
