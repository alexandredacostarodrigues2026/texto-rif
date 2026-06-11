from pathlib import Path

from fastapi import Depends, FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Base
from app.db.session import engine, get_db
from app.services.learning import aprender_banco_brasil
from app.services.processor import processar_lote, save_uploads


settings = get_settings()
app = FastAPI(title=settings.app_name)
templates = Jinja2Templates(directory="app/templates")


@app.on_event("startup")
def startup() -> None:
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    if settings.enable_db_write:
        Base.metadata.create_all(bind=engine)


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/processar")
async def processar(
    comunicacoes_csv: UploadFile = File(...),
    envolvidos_csv: UploadFile = File(...),
    ocorrencias_csv: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> JSONResponse:
    saved = save_uploads(
        settings.upload_dir,
        [
            (comunicacoes_csv.filename or "comunicacoes.csv", await comunicacoes_csv.read()),
            (envolvidos_csv.filename or "envolvidos.csv", await envolvidos_csv.read()),
            (ocorrencias_csv.filename or "ocorrencias.csv", await ocorrencias_csv.read()),
        ],
    )
    comunicacoes_path = saved[comunicacoes_csv.filename or "comunicacoes.csv"]
    envolvidos_path = saved[envolvidos_csv.filename or "envolvidos.csv"]
    ocorrencias_path = saved[ocorrencias_csv.filename or "ocorrencias.csv"]
    payload = processar_lote(comunicacoes_path, envolvidos_path, ocorrencias_path, db=db)
    return JSONResponse(payload)


@app.post("/processar-local")
def processar_local(
    comunicacoes_csv: str,
    envolvidos_csv: str,
    ocorrencias_csv: str,
    db: Session = Depends(get_db),
) -> JSONResponse:
    payload = processar_lote(Path(comunicacoes_csv), Path(envolvidos_csv), Path(ocorrencias_csv), db=db)
    return JSONResponse(payload)


@app.post("/aprender/banco-brasil")
def aprender_bb(pasta_relatorios: str = "bb") -> JSONResponse:
    output_path = Path("modelos") / "modelo_banco_brasil.json"
    modelo = aprender_banco_brasil(Path(pasta_relatorios), output_path)
    return JSONResponse({"modelo": modelo, "arquivo": str(output_path)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
