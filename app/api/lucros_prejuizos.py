"""Router de Lucros e Prejuízos (quadro 3.1.4)."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia
from app.models.lucros_prejuizos import LucrosPrejuizosMovimentacao

router = APIRouter()


class MovimentacaoIn(BaseModel):
    conta: str
    valor: Decimal = Decimal("0")


class MovimentacaoOut(MovimentacaoIn):
    id: int
    competencia_id: int

    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/lucros-prejuizos", response_model=list[MovimentacaoOut])
def listar(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return db.query(LucrosPrejuizosMovimentacao).filter(
        LucrosPrejuizosMovimentacao.competencia_id == competencia_id
    ).all()


@router.post("/{competencia_id}/lucros-prejuizos", response_model=MovimentacaoOut, status_code=201)
def criar(competencia_id: int, data: MovimentacaoIn, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    mov = LucrosPrejuizosMovimentacao(competencia_id=competencia_id, **data.model_dump())
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov
