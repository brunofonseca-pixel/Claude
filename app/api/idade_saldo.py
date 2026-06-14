"""Router de Idade do Saldo (quadros 3.1.2 e 3.1.3)."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia
from app.models.idade_saldo import IdadeSaldoAtivo, IdadeSaldoPassivo

router = APIRouter()


class IdadeSaldoIn(BaseModel):
    elemento: str
    vencimento: str
    valor: Decimal = Decimal("0")


class IdadeSaldoOut(IdadeSaldoIn):
    id: int
    competencia_id: int

    model_config = {"from_attributes": True}


# Ativo
@router.get("/{competencia_id}/idade-saldo/ativo", response_model=list[IdadeSaldoOut])
def listar_ativo(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return db.query(IdadeSaldoAtivo).filter(IdadeSaldoAtivo.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/idade-saldo/ativo", response_model=IdadeSaldoOut, status_code=201)
def criar_ativo(competencia_id: int, data: IdadeSaldoIn, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    lanc = IdadeSaldoAtivo(competencia_id=competencia_id, **data.model_dump())
    db.add(lanc)
    db.commit()
    db.refresh(lanc)
    return lanc


# Passivo
@router.get("/{competencia_id}/idade-saldo/passivo", response_model=list[IdadeSaldoOut])
def listar_passivo(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return db.query(IdadeSaldoPassivo).filter(IdadeSaldoPassivo.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/idade-saldo/passivo", response_model=IdadeSaldoOut, status_code=201)
def criar_passivo(competencia_id: int, data: IdadeSaldoIn, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    lanc = IdadeSaldoPassivo(competencia_id=competencia_id, **data.model_dump())
    db.add(lanc)
    db.commit()
    db.refresh(lanc)
    return lanc
