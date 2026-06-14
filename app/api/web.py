"""Router de interface web (HTML)."""
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia
from app.models.operadora import Operadora

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

router = APIRouter()


@router.get("/operadoras", response_class=HTMLResponse)
async def web_operadoras(request: Request, db: Session = Depends(get_db)):
    operadoras = db.query(Operadora).order_by(Operadora.registro_ans).all()
    return templates.TemplateResponse(
        request, "operadoras.html", {"operadoras": operadoras}
    )


@router.get("/competencias", response_class=HTMLResponse)
async def web_competencias(request: Request, db: Session = Depends(get_db)):
    competencias = (
        db.query(Competencia)
        .order_by(Competencia.ano.desc(), Competencia.mes.desc())
        .all()
    )
    return templates.TemplateResponse(
        request, "competencias.html", {"competencias": competencias}
    )
