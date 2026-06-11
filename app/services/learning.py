import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from app.services.documents import extract_text
from app.services.report_generator import extract_report_structure


def aprender_banco_brasil(relatorios_dir: Path, output_path: Path) -> dict[str, Any]:
    documentos = sorted(path for path in relatorios_dir.rglob("*.docx"))
    estruturas: list[dict[str, Any]] = []
    frases = Counter()
    indexadores: list[int] = []

    for documento in documentos:
        indexador = indexador_from_filename(documento.name)
        if indexador is not None:
            indexadores.append(indexador)
        text = extract_text(documento)
        estrutura = extract_report_structure(text)
        estrutura["arquivo"] = str(documento)
        estrutura["indexador"] = indexador
        estruturas.append(estrutura)
        frases.update(estrutura["frases_recorrentes"])

    modelo = {
        "banco": "Banco do Brasil",
        "versao": datetime.utcnow().strftime("%Y%m%d%H%M%S"),
        "gerado_em": datetime.utcnow().isoformat(),
        "total_documentos": len(documentos),
        "indexadores_aprendidos": sorted(indexadores),
        "estrutura_documental": {
            "secoes_esperadas": ["Titular", "Resumo Financeiro", "Ocorrencias", "Envolvidos", "Informacoes Adicionais", "Sintese"],
            "estruturas_observadas": estruturas,
        },
        "frases_recorrentes": [{"frase": frase, "frequencia": freq} for frase, freq in frases.most_common()],
        "campos_csv_utilizados": [
            "Indexador",
            "idComunicacao",
            "CodigoSegmento",
            "nomeComunicante",
            "CidadeAgencia",
            "UFAgencia",
            "NumeroAgencia",
            "informacoesAdicionais",
            "CampoA",
            "CampoB",
            "CampoC",
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(modelo, ensure_ascii=False, indent=2), encoding="utf-8")
    return modelo


def indexador_from_filename(name: str) -> int | None:
    match = re.search(r"Indexador\s+(\d+)", name, re.IGNORECASE)
    return int(match.group(1)) if match else None
