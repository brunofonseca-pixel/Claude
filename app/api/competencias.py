"""Router de Competencias."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia
from app.models.operadora import Operadora

router = APIRouter()


class CompetenciaIn(BaseModel):
    operadora_id: int
    ano: int
    mes: int


class CompetenciaOut(BaseModel):
    id: int
    operadora_id: int
    ano: int
    mes: int
    status: str

    model_config = {"from_attributes": True}


@router.get("/", response_model=list[CompetenciaOut])
def listar(db: Session = Depends(get_db)):
    return db.query(Competencia).order_by(Competencia.ano.desc(), Competencia.mes.desc()).all()


@router.post("/", response_model=CompetenciaOut, status_code=201)
def criar(data: CompetenciaIn, db: Session = Depends(get_db)):
    op = db.get(Operadora, data.operadora_id)
    if not op:
        raise HTTPException(404, "Operadora não encontrada")
    comp = Competencia(**data.model_dump())
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return comp


@router.get("/{competencia_id}", response_model=CompetenciaOut)
def obter(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return comp


@router.delete("/{competencia_id}", status_code=204)
def deletar(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    db.delete(comp)
    db.commit()
