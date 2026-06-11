# Agente IA RIF

Aplicacao interna para gerar relatorios investigativos DOCX a partir dos CSVs do RIF.

Nesta versao, o arquivo mestre e `RIFxxxxx_Comunicacoes.csv`. Apenas registros com `CodigoSegmento = 41` sao processados.

## Como rodar em desenvolvimento

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Abra `http://localhost:8000`.

## Processamento via API

`POST /processar` recebe:

- `comunicacoes_csv`: arquivo `RIFxxxxx_Comunicacoes.csv`
- `envolvidos_csv`: arquivo `RIFxxxxx_Envolvidos.csv`
- `ocorrencias_csv`: arquivo `RIFxxxxx_Ocorrencias.csv`

Ao final, a pasta configurada em `OUTPUT_DIR` recebe um JSON e um DOCX por indexador valido, alem dos logs.

## Regra de processamento

1. Ler `Comunicacoes.csv`.
2. Filtrar `CodigoSegmento = 41`.
3. Obter os indexadores validos.
4. Filtrar `Envolvidos.csv` e `Ocorrencias.csv` pelos mesmos indexadores.
5. Registrar log para indexadores encontrados nos arquivos auxiliares, mas ausentes no mestre.
6. Gerar `Indexador_XXX.json` e `Indexador_XXX.docx`.

## Aprendizado Banco do Brasil

`POST /aprender/banco-brasil?pasta_relatorios=bb` le os DOCX historicos e gera:

```text
modelos/modelo_banco_brasil.json
```

## Configuracao

- `OUTPUT_DIR`: pasta de saida. Padrao: `outputs`
- `UPLOAD_DIR`: pasta temporaria de uploads. Padrao: `uploads`
- `DATABASE_URL`: URL PostgreSQL para evolucao futura.
- `ENABLE_DB_WRITE`: `true` para persistir no PostgreSQL em versoes futuras.
