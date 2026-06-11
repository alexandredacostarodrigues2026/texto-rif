import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document

from app.services.csv_import import get_value


def write_indexador_outputs(consolidado: dict[str, Any], output_dir: Path) -> dict[str, str]:
    indexador = int(consolidado["indexador"])
    indexador_text = f"{indexador:03d}"
    index_dir = output_dir / f"Indexador_{indexador_text}"
    index_dir.mkdir(parents=True, exist_ok=True)

    json_path = index_dir / f"Indexador_{indexador_text}.json"
    docx_path = index_dir / f"Indexador_{indexador_text}.docx"

    json_path.write_text(json.dumps(consolidado, ensure_ascii=False, indent=2), encoding="utf-8")
    write_docx(consolidado, docx_path)
    return {"json": str(json_path), "docx": str(docx_path)}


def write_docx(consolidado: dict[str, Any], path: Path) -> None:
    document = Document()
    comunicacao = consolidado["comunicacao"]
    envolvidos = consolidado["envolvidos"]
    ocorrencias = consolidado["ocorrencias"]

    document.add_heading(f"Relatorio Investigativo - Indexador {int(consolidado['indexador']):03d}", level=1)
    document.add_paragraph(f"RIF: {consolidado['rif']}")
    document.add_paragraph(f"Id Comunicacao: {consolidado.get('id_comunicacao') or '-'}")
    document.add_paragraph(f"Comunicante: {get_value(comunicacao, 'nomeComunicante', 'Banco Comunicante') or '-'}")
    document.add_paragraph(f"Segmento: {consolidado.get('codigo_segmento')} - SFN - Atipicas")

    document.add_heading("Titular", level=2)
    document.add_paragraph(f"Nome: {titular_nome(comunicacao, envolvidos) or '-'}")
    document.add_paragraph(f"CPF/CNPJ: {titular_documento(comunicacao, envolvidos) or '-'}")
    document.add_paragraph(f"Agencia: {get_value(comunicacao, 'NumeroAgencia', 'Numero Agencia') or '-'}")
    document.add_paragraph(f"Municipio: {municipio(comunicacao) or '-'}")
    document.add_paragraph(f"Periodo: {periodo(comunicacao) or '-'}")

    document.add_heading("Resumo Financeiro", level=2)
    document.add_paragraph(f"Total: R$ {get_value(comunicacao, 'CampoA', 'Total') or '-'}")
    document.add_paragraph(f"Credito: R$ {get_value(comunicacao, 'CampoB', 'Valor Credito') or '-'}")
    document.add_paragraph(f"Debito: R$ {get_value(comunicacao, 'CampoC', 'Valor Debito') or '-'}")

    document.add_heading("Ocorrencias", level=2)
    if ocorrencias:
        for ocorrencia in ocorrencias:
            codigo = get_value(ocorrencia, "idOcorrencia", "Codigo", "Código")
            descricao = get_value(ocorrencia, "Ocorrencia", "Descrição", "Descricao")
            document.add_paragraph(f"{codigo} - {descricao}", style="List Bullet")
    else:
        document.add_paragraph("Nenhuma ocorrencia vinculada ao indexador.")

    document.add_heading("Envolvidos", level=2)
    if envolvidos:
        table = document.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        table.rows[0].cells[0].text = "Documento"
        table.rows[0].cells[1].text = "Nome"
        table.rows[0].cells[2].text = "Papel"
        for envolvido in envolvidos:
            cells = table.add_row().cells
            cells[0].text = get_value(envolvido, "cpfCnpjEnvolvido", "CPF/CNPJ")
            cells[1].text = get_value(envolvido, "nomeEnvolvido", "Nome")
            cells[2].text = get_value(envolvido, "tipoEnvolvido", "Papel")
    else:
        document.add_paragraph("Nenhum envolvido vinculado ao indexador.")

    document.add_heading("Sintese", level=2)
    document.add_paragraph(build_sintese(consolidado))

    document.add_heading("Informacoes Adicionais", level=2)
    document.add_paragraph(get_value(comunicacao, "informacoesAdicionais", "Informações Adicionais") or "-")
    document.add_paragraph(f"Gerado automaticamente em {datetime.now().strftime('%d/%m/%Y %H:%M')}.")
    document.save(path)


def titular_nome(comunicacao: dict[str, str], envolvidos: list[dict[str, str]]) -> str:
    for candidate in ("Titular", "NomeTitular", "nomeTitular", "Nome"):
        value = get_value(comunicacao, candidate)
        if value:
            return value
    for envolvido in envolvidos:
        if "titular" in get_value(envolvido, "tipoEnvolvido", "Papel").lower():
            return get_value(envolvido, "nomeEnvolvido", "Nome")
    return ""


def titular_documento(comunicacao: dict[str, str], envolvidos: list[dict[str, str]]) -> str:
    for candidate in ("cpfCnpjTitular", "CPF/CNPJ", "Documento"):
        value = get_value(comunicacao, candidate)
        if value:
            return value
    for envolvido in envolvidos:
        if "titular" in get_value(envolvido, "tipoEnvolvido", "Papel").lower():
            return get_value(envolvido, "cpfCnpjEnvolvido", "CPF/CNPJ")
    return ""


def municipio(comunicacao: dict[str, str]) -> str:
    cidade = get_value(comunicacao, "CidadeAgencia", "Municipio")
    uf = get_value(comunicacao, "UFAgencia", "UF")
    return f"{cidade}/{uf}" if cidade and uf else cidade


def periodo(comunicacao: dict[str, str]) -> str:
    inicio = get_value(comunicacao, "Data_da_operacao", "Data Operacao")
    fim = get_value(comunicacao, "DataFimFato", "Data Fim Fato")
    return f"{inicio} a {fim}" if inicio and fim else inicio or fim


def build_sintese(consolidado: dict[str, Any]) -> str:
    comunicacao = consolidado["comunicacao"]
    titular = titular_nome(comunicacao, consolidado["envolvidos"]) or "O titular"
    credito = get_value(comunicacao, "CampoB", "Valor Credito") or "valor nao informado"
    debito = get_value(comunicacao, "CampoC", "Valor Debito") or "valor nao informado"
    quantidade_ocorrencias = len(consolidado["ocorrencias"])
    return (
        f"{titular} apresentou movimentacao comunicada pelo Banco do Brasil, "
        f"com creditos de R$ {credito} e debitos de R$ {debito}. "
        f"Foram vinculadas {quantidade_ocorrencias} ocorrencia(s) ao indexador. "
        "O conteudo deve ser revisado pelo auditor antes da entrega final."
    )


def extract_report_structure(text: str) -> dict[str, Any]:
    headings = []
    for label in ("Resumo", "Ocorrencias", "Envolvidos", "Informacoes", "Conclusao", "Fundamentacao"):
        if re.search(label, text, re.IGNORECASE):
            headings.append(label)
    return {
        "tamanho_texto": len(text),
        "secoes_detectadas": headings,
        "frases_recorrentes": recurring_phrases(text),
    }


def recurring_phrases(text: str) -> list[str]:
    candidates = [
        "movimentacao atipica",
        "incompativel com",
        "indicios do crime de lavagem de dinheiro",
        "sem aparente justificativa",
        "depositos de valores",
    ]
    lower = text.lower()
    return [phrase for phrase in candidates if phrase in lower]
