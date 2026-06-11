import re
from pathlib import Path
from typing import Any

from app.parsers.base import BancoParser, ParserResult


DOCUMENT_RE = r"\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{11}|\d{14}"


class BancoBrasilParser(BancoParser):
    banco = "Banco do Brasil"

    def identificar(self, path: Path, text: str) -> bool:
        haystack = f"{path.name}\n{text[:2000]}".upper()
        return "BANCO DO BRASIL" in haystack or "COMUNICANTE: BANCO DO BRASIL" in haystack

    def extrair(self, path: Path, text: str) -> ParserResult:
        normalized = normalize_text(text)
        dados: dict[str, Any] = {
            "comunicacao": self._comunicacao(path, normalized),
            "titular": self._titular(normalized),
            "valores": self._valores(normalized),
            "envolvidos": self._envolvidos(normalized),
            "ocorrencias": self._ocorrencias(normalized),
            "resumo_credito": self._resumo(normalized, "CREDITO"),
            "resumo_debito": self._resumo(normalized, "DEBITO"),
            "remetentes": self._pessoas_movimento(normalized, "remetentes"),
            "destinatarios": self._pessoas_movimento(normalized, "destinatarios"),
            "informacao_complementar": self._informacao_complementar(normalized),
        }
        result = ParserResult(banco=self.banco, arquivo=str(path), dados=dados)
        result.inconsistencias.extend(self.validar(result))
        return result

    def _comunicacao(self, path: Path, text: str) -> dict[str, Any]:
        return {
            "rif": clean_number(field(text, "RIF")),
            "indexador": int_or_none(field(text, "Indexador")) or indexador_from_filename(path.name),
            "id_comunicacao": clean_number(field(text, "Id Comunicação") or field(text, "Id Comunicacao")),
            "segmento": field(text, "Segmento"),
            "periodo": field(text, "Data/Período") or field(text, "Data/Periodo"),
            "cidade": field(text, "Local da Comunicação") or field(text, "Local da Comunicacao"),
            "agencia_comunicante": field(text, "Agência Comunicante (Nome / Número)")
            or field(text, "Agencia Comunicante (Nome / Numero)"),
            "banco": self.banco,
            "arquivo_origem": str(path),
        }

    def _titular(self, text: str) -> dict[str, Any]:
        raw = field(text, "Titular(es)") or ""
        doc = re.search(DOCUMENT_RE, raw)
        nome = re.sub(r"\s*\([^)]*\)\s*", " ", raw).strip() if raw else None
        return {
            "nome": nome,
            "cpf_cnpj": doc.group(0) if doc else None,
            "agencia": field(text, "Agência do(s) Titular(es)") or field(text, "Agencia do(s) Titular(es)"),
            "conta": field(text, "Conta do(s) Titular(es)"),
            "data_abertura": field(text, "Data de Abertura da Conta"),
            "data_atualizacao": field(text, "Data da Última Atualização da Conta")
            or field(text, "Data da Ultima Atualizacao da Conta"),
        }

    def _valores(self, text: str) -> dict[str, float | None]:
        return {
            "total": money(field(text, "Total")),
            "credito": money(field(text, "Valor do Crédito") or field(text, "Valor do Credito")),
            "debito": money(field(text, "Valor do Débito") or field(text, "Valor do Debito")),
            "provisionamento": money(field(text, "Valor do Provisionamento")),
            "proposta": money(field(text, "Valor da Proposta")),
        }

    def _envolvidos(self, text: str) -> list[dict[str, str | None]]:
        block = section(text, "Envolvidos:", ["Informações Adicionais:", "Informacoes Adicionais:", "Ocorrências:", "Ocorrencias:"])
        items: list[dict[str, str | None]] = []
        for line in block.splitlines():
            match = re.match(rf"^\s*({DOCUMENT_RE})\s+-\s+(.+?)\s+-\s+([A-Za-zÀ-ÿ ]+)\s*$", line)
            if match:
                items.append({"documento": match.group(1), "nome": match.group(2).strip(), "papel": match.group(3).strip()})
        return items

    def _ocorrencias(self, text: str) -> list[dict[str, str | None]]:
        block = section(text, "Ocorrências:", ["Informações Adicionais:", "Informacoes Adicionais:", "Envolvidos:"])
        found: list[dict[str, str | None]] = []
        for line in block.splitlines():
            match = re.match(r"^\s*([IVX]+-[a-z]|[A-Z]-[a-z]|[0-9]{3,5})\s+-\s+(.+)$", line, re.IGNORECASE)
            if match:
                descricao = match.group(2).strip()
                base = None
                if "Banco Central" in descricao:
                    descricao, base = descricao.split("Banco Central", 1)
                    base = "Banco Central" + base
                found.append({"codigo": match.group(1), "descricao": descricao.strip(), "base_legal": base})
        return found

    def _resumo(self, text: str, kind: str) -> list[dict[str, Any]]:
        block = movement_section(text, kind)
        rows: list[dict[str, Any]] = []
        for line in block.splitlines():
            match = re.match(r"^\s*(\d+)\s+(.+?)\s+-\s+R\$\s*([\d\.\,]+)", line, re.IGNORECASE)
            if match:
                rows.append({"tipo": match.group(2).strip().upper(), "quantidade": int(match.group(1)), "valor": money(match.group(3))})
        return rows

    def _pessoas_movimento(self, text: str, role: str) -> list[dict[str, Any]]:
        if role == "remetentes":
            block = section(
                text,
                "Principais remetentes/depositantes identificados:",
                ["Resumo de lançamentos a DEBITO", "Resumo de lançamentos a DÉBITO", "Principais destinatários"],
            )
        else:
            block = section(
                text,
                "Principais destinatários",
                ["Esclarecimentos", "Informações Adicionais", "Informacoes Adicionais"],
            )
        return parse_people_amounts(block)

    def _informacao_complementar(self, text: str) -> str:
        return section(text, "Informações Adicionais:", []) or section(text, "Informacoes Adicionais:", []) or text


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return text


def field(text: str, label: str) -> str | None:
    pattern = rf"(?im)^\s*{re.escape(label)}\s*:\s*(.+?)\s*$"
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None


def section(text: str, start: str, end_markers: list[str]) -> str:
    start_idx = text.find(start)
    if start_idx < 0:
        return ""
    content_start = start_idx + len(start)
    end_idx = len(text)
    for marker in end_markers:
        pos = text.find(marker, content_start)
        if pos >= 0:
            end_idx = min(end_idx, pos)
    return text[content_start:end_idx].strip()


def movement_section(text: str, kind: str) -> str:
    label_variants = [f"Resumo de lançamentos a {kind}", f"Resumo de lançamentos a {kind.lower()}"]
    if kind == "CREDITO":
        label_variants.extend(["Resumo de lançamentos a CRÉDITO", "Resumo de lançamentos a Crédito"])
        end_markers = ["Principais remetentes/depositantes identificados:", "Resumo de lançamentos a DEBITO", "Resumo de lançamentos a DÉBITO"]
    else:
        label_variants.extend(["Resumo de lançamentos a DÉBITO", "Resumo de lançamentos a Débito"])
        end_markers = ["Principais destinatários", "Esclarecimentos", "Informações Adicionais"]
    for label in label_variants:
        block = section(text, label, end_markers)
        if block:
            return block
    return ""


def parse_people_amounts(block: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    i = 0
    while i < len(lines):
        header = re.match(rf"^(.+?)\s+-\s+({DOCUMENT_RE})$", lines[i])
        if not header:
            i += 1
            continue
        atividade = None
        quantidade = None
        valor = None
        if i + 1 < len(lines) and lines[i + 1].startswith("("):
            atividade = lines[i + 1].strip("()")
            i += 1
        if i + 1 < len(lines):
            amount = re.search(r"(\d+)\s+lançamento\(s\).*?R\$\s*([\d\.\,]+)", lines[i + 1], re.IGNORECASE)
            if amount:
                quantidade = int(amount.group(1))
                valor = money(amount.group(2))
                i += 1
        rows.append(
            {
                "nome": header.group(1).strip(),
                "cpf_cnpj": header.group(2),
                "atividade": atividade,
                "quantidade": quantidade,
                "valor": valor,
            }
        )
        i += 1
    return rows


def clean_number(value: str | None) -> str | None:
    if not value:
        return None
    return re.sub(r"[^\d]", "", value)


def int_or_none(value: str | None) -> int | None:
    clean = clean_number(value)
    return int(clean) if clean else None


def indexador_from_filename(name: str) -> int | None:
    match = re.search(r"Indexador\s+(\d+)", name, re.IGNORECASE)
    return int(match.group(1)) if match else None


def money(value: str | None) -> float | None:
    if not value:
        return None
    clean = re.sub(r"[^\d,.-]", "", value).replace(".", "").replace(",", ".")
    try:
        return float(clean)
    except ValueError:
        return None
