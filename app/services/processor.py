from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import get_settings
from app.services.csv_import import filter_master_comunicacoes, get_indexador, get_rif_from_filename
from app.services.csv_import import get_segmento, get_value, read_semicolon_csv, rows_by_indexador
from app.services.exporter import write_batch_logs
from app.services.report_generator import write_indexador_outputs


def processar_lote(
    comunicacoes_csv: Path,
    envolvidos_csv: Path,
    ocorrencias_csv: Path,
    db: Any | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    comunicacoes = read_semicolon_csv(comunicacoes_csv)
    envolvidos = read_semicolon_csv(envolvidos_csv)
    ocorrencias = read_semicolon_csv(ocorrencias_csv)

    comunicacoes_segmento_41 = filter_master_comunicacoes(comunicacoes, "41")
    comunicacoes_por_indexador = rows_by_indexador(comunicacoes_segmento_41)
    todos_indexadores_mestre = {indexador for indexador in rows_by_indexador(comunicacoes)}
    indexadores_validos = set(comunicacoes_por_indexador)

    envolvidos_por_indexador = rows_by_indexador(envolvidos)
    ocorrencias_por_indexador = rows_by_indexador(ocorrencias)

    logs: list[dict[str, str]] = []
    log_indexadores_fora_do_mestre("Envolvidos.csv", envolvidos_por_indexador, todos_indexadores_mestre, logs)
    log_indexadores_fora_do_mestre("Ocorrencias.csv", ocorrencias_por_indexador, todos_indexadores_mestre, logs)

    rif = get_rif_from_filename(comunicacoes_csv)
    output_root = settings.output_dir / f"rif_{rif}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    documentos_payload: list[dict[str, Any]] = []

    for indexador in sorted(indexadores_validos):
        comunicacao = choose_comunicacao(comunicacoes_por_indexador[indexador], logs)
        consolidado = {
            "rif": rif,
            "indexador": indexador,
            "id_comunicacao": get_value(comunicacao, "idComunicacao", "Id Comunicacao"),
            "codigo_segmento": get_segmento(comunicacao),
            "banco": get_value(comunicacao, "nomeComunicante", "Banco Comunicante") or "Banco do Brasil",
            "comunicacao": comunicacao,
            "envolvidos": envolvidos_por_indexador.get(indexador, []),
            "ocorrencias": ocorrencias_por_indexador.get(indexador, []),
            "logs": [],
        }
        if not consolidado["envolvidos"]:
            consolidado["logs"].append("Indexador sem registros em Envolvidos.csv")
        if not consolidado["ocorrencias"]:
            consolidado["logs"].append("Indexador sem registros em Ocorrencias.csv")
        for mensagem in consolidado["logs"]:
            logs.append({"nivel": "WARN", "arquivo": "", "mensagem": f"Indexador {indexador}: {mensagem}"})
        consolidado["arquivos_saida"] = write_indexador_outputs(consolidado, output_root)
        documentos_payload.append(consolidado)

    payload = {
        "rif": rif,
        "processado_em": datetime.utcnow().isoformat(),
        "codigo_segmento_processado": "41",
        "total_comunicacoes": len(comunicacoes),
        "total_indexadores_validos": len(indexadores_validos),
        "indexadores_validos": sorted(indexadores_validos),
        "documentos_gerados": documentos_payload,
        "logs": logs,
    }
    payload["arquivo_log"] = write_batch_logs(logs, output_root)
    return payload


def save_uploads(base_dir: Path, files: list[tuple[str, bytes]]) -> dict[str, Path]:
    batch_dir = base_dir / datetime.utcnow().strftime("%Y%m%d_%H%M%S") / uuid4().hex[:8]
    batch_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}
    for filename, content in files:
        path = batch_dir / Path(filename).name
        path.write_bytes(content)
        saved[filename] = path
    return saved


def choose_comunicacao(rows: list[dict[str, str]], logs: list[dict[str, str]]) -> dict[str, str]:
    if len(rows) > 1:
        indexador = get_indexador(rows[0])
        logs.append({"nivel": "WARN", "arquivo": "Comunicacoes.csv", "mensagem": f"Indexador {indexador} possui mais de uma comunicacao segmento 41; usando a primeira."})
    return rows[0]


def log_indexadores_fora_do_mestre(
    origem: str,
    rows_by_idx: dict[int, list[dict[str, str]]],
    mestre_indexadores: set[int],
    logs: list[dict[str, str]],
) -> None:
    for indexador in sorted(set(rows_by_idx) - mestre_indexadores):
        logs.append(
            {
                "nivel": "WARN",
                "arquivo": origem,
                "mensagem": f"Indexador {indexador} encontrado em {origem} mas inexistente em Comunicacoes.csv.",
            }
        )
