"""Entry point do FastAPI."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api import (
    balancete, competencias, consolidado, conversores, excel, idade_saldo, lucros_prejuizos,
    operadoras, quadros_core, quadros_opcionais, validacao, web,
)
from app.config import get_settings

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.transmissao_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)

app.include_router(operadoras.router, prefix="/operadoras", tags=["operadoras"])
app.include_router(competencias.router, prefix="/competencias", tags=["competencias"])
app.include_router(balancete.router, prefix="/competencias", tags=["balancete"])
app.include_router(idade_saldo.router, prefix="/competencias", tags=["idade-saldo"])
app.include_router(lucros_prejuizos.router, prefix="/competencias", tags=["lucros-prejuizos"])
app.include_router(quadros_core.router, prefix="/competencias", tags=["quadros-core"])
app.include_router(quadros_opcionais.router, prefix="/competencias", tags=["quadros-opcionais"])
app.include_router(validacao.router, prefix="/competencias", tags=["validacao"])
app.include_router(excel.router, prefix="/competencias", tags=["excel"])
app.include_router(consolidado.router, prefix="/competencias", tags=["consolidado"])
app.include_router(conversores.router, tags=["conversores"])
app.include_router(web.router, prefix="/web", tags=["web"])

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request,
        "home.html",
        {"title": "SIPSIM-SBF"})


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
