import csv
import json
from pathlib import Path
from typing import Any


def write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    rif = payload.get("rif") or "sem_rif"
    json_path = output_dir / f"rif_{rif}_estruturado.json"
    csv_path = output_dir / f"rif_{rif}_comunicacoes.csv"
    log_path = output_dir / f"rif_{rif}_logs.csv"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_comunicacoes_csv(payload, csv_path)
    write_logs_csv(payload, log_path)
    return {"json": str(json_path), "csv": str(csv_path), "logs": str(log_path)}


def write_comunicacoes_csv(payload: dict[str, Any], path: Path) -> None:
    fieldnames = [
        "rif",
        "indexador",
        "id_comunicacao",
        "banco",
        "titular_nome",
        "titular_cpf_cnpj",
        "total",
        "credito",
        "debito",
        "arquivo_origem",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        for item in payload.get("documentos", []):
            comunicacao = item.get("comunicacao", {})
            titular = item.get("titular", {})
            valores = item.get("valores", {})
            writer.writerow(
                {
                    "rif": comunicacao.get("rif"),
                    "indexador": comunicacao.get("indexador"),
                    "id_comunicacao": comunicacao.get("id_comunicacao"),
                    "banco": comunicacao.get("banco"),
                    "titular_nome": titular.get("nome"),
                    "titular_cpf_cnpj": titular.get("cpf_cnpj"),
                    "total": valores.get("total"),
                    "credito": valores.get("credito"),
                    "debito": valores.get("debito"),
                    "arquivo_origem": comunicacao.get("arquivo_origem"),
                }
            )


def write_logs_csv(payload: dict[str, Any], path: Path) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["nivel", "arquivo", "mensagem"], delimiter=";")
        writer.writeheader()
        for log in payload.get("logs", []):
            writer.writerow(log)


def write_batch_logs(logs: list[dict[str, str]], output_dir: Path) -> str:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "logs_processamento.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["nivel", "arquivo", "mensagem"], delimiter=";")
        writer.writeheader()
        for log in logs:
            writer.writerow(log)
    return str(path)
