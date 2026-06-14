"""Router de Quadros Core (seção 3.2)."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia
from app.models.quadros_core import (
    AgrupamentoContratosLancamento,
    CoberturaAssistencialLancamento,
    ContraprestacoesPecuniariasLancamento,
    CorresponsabilidadeCedidaLancamento,
    EventosIndenizaveisLancamento,
    SpeslLancamento,
)

router = APIRouter()


# ---- SPESL ----
class SpeslIn(BaseModel):
    tipo_contrato: str
    aviso: str
    atendimento: str
    quantidade: int = 0
    valor: Decimal = Decimal("0")


class SpeslOut(SpeslIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/spesl", response_model=list[SpeslOut])
def listar_spesl(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(SpeslLancamento).filter(SpeslLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/spesl", response_model=SpeslOut, status_code=201)
def criar_spesl(competencia_id: int, data: SpeslIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = SpeslLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Cobertura Assistencial ----
class CoberturaIn(BaseModel):
    plano: str
    procedimento: str
    origem: str
    quantidade: int = 0
    valor: Decimal = Decimal("0")


class CoberturaOut(CoberturaIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/cobertura-assistencial", response_model=list[CoberturaOut])
def listar_cobertura(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(CoberturaAssistencialLancamento).filter(
        CoberturaAssistencialLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/cobertura-assistencial", response_model=CoberturaOut, status_code=201)
def criar_cobertura(competencia_id: int, data: CoberturaIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = CoberturaAssistencialLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Agrupamento de Contratos ----
class AgrupamentoIn(BaseModel):
    plano: str
    movimentacao: str
    quantidade: int = 0


class AgrupamentoOut(AgrupamentoIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/agrupamento-contratos", response_model=list[AgrupamentoOut])
def listar_agrupamento(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(AgrupamentoContratosLancamento).filter(
        AgrupamentoContratosLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/agrupamento-contratos", response_model=AgrupamentoOut, status_code=201)
def criar_agrupamento(competencia_id: int, data: AgrupamentoIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = AgrupamentoContratosLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Eventos Indenizáveis ----
class EventoIn(BaseModel):
    secao: str
    movimentacao: str
    valor: Decimal = Decimal("0")


class EventoOut(EventoIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/eventos-indenizaveis", response_model=list[EventoOut])
def listar_eventos(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(EventosIndenizaveisLancamento).filter(
        EventosIndenizaveisLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/eventos-indenizaveis", response_model=EventoOut, status_code=201)
def criar_evento(competencia_id: int, data: EventoIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = EventosIndenizaveisLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Corresponsabilidade Cedida ----
class CorrespIn(BaseModel):
    movimentacao: str
    valor: Decimal = Decimal("0")


class CorrespOut(CorrespIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/corresponsabilidade-cedida", response_model=list[CorrespOut])
def listar_corresp(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(CorresponsabilidadeCedidaLancamento).filter(
        CorresponsabilidadeCedidaLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/corresponsabilidade-cedida", response_model=CorrespOut, status_code=201)
def criar_corresp(competencia_id: int, data: CorrespIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = CorresponsabilidadeCedidaLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Contraprestações Pecuniárias ----
class ContraprestacaoIn(BaseModel):
    plano: str
    cobertura: str
    valor: Decimal = Decimal("0")


class ContraprestacaoOut(ContraprestacaoIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/contraprestacoes-pecuniarias", response_model=list[ContraprestacaoOut])
def listar_contraprestacoes(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(ContraprestacoesPecuniariasLancamento).filter(
        ContraprestacoesPecuniariasLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/contraprestacoes-pecuniarias", response_model=ContraprestacaoOut, status_code=201)
def criar_contraprestacao(competencia_id: int, data: ContraprestacaoIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = ContraprestacoesPecuniariasLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


def _check(db: Session, competencia_id: int) -> Competencia:
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return comp
