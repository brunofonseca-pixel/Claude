"""Router de Balancete (quadro 3.1.1)."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.balancete import BalanceteLancamento
from app.models.competencia import Competencia

router = APIRouter()


class LancamentoIn(BaseModel):
    conta_ans_codigo: str
    saldo_inicial: Decimal = Decimal("0")
    debitos: Decimal = Decimal("0")
    creditos: Decimal = Decimal("0")
    saldo_final: Decimal = Decimal("0")


class LancamentoOut(LancamentoIn):
    id: int
    competencia_id: int

    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/balancete", response_model=list[LancamentoOut])
def listar(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return db.query(BalanceteLancamento).filter(
        BalanceteLancamento.competencia_id == competencia_id
    ).order_by(BalanceteLancamento.conta_ans_codigo).all()


@router.post("/{competencia_id}/balancete", response_model=LancamentoOut, status_code=201)
def criar(competencia_id: int, data: LancamentoIn, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    lanc = BalanceteLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(lanc)
    db.commit()
    db.refresh(lanc)
    return lanc


@router.put("/{competencia_id}/balancete/{lancamento_id}", response_model=LancamentoOut)
def atualizar(competencia_id: int, lancamento_id: int, data: LancamentoIn, db: Session = Depends(get_db)):
    lanc = db.get(BalanceteLancamento, lancamento_id)
    if not lanc or lanc.competencia_id != competencia_id:
        raise HTTPException(404, "Lançamento não encontrado")
    for k, v in data.model_dump().items():
        setattr(lanc, k, v)
    db.commit()
    db.refresh(lanc)
    return lanc


@router.delete("/{competencia_id}/balancete/{lancamento_id}", status_code=204)
def deletar(competencia_id: int, lancamento_id: int, db: Session = Depends(get_db)):
    lanc = db.get(BalanceteLancamento, lancamento_id)
    if not lanc or lanc.competencia_id != competencia_id:
        raise HTTPException(404, "Lançamento não encontrado")
    db.delete(lanc)
    db.commit()
