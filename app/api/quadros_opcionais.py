"""Router de Quadros Opcionais (seção 3.3)."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia
from app.models.quadros_opcionais import (
    AtivoImobiliarioLancamento,
    CreditosDebitosCrcLancamento,
    FluxoCaixaLancamento,
    FundoComumLancamento,
    FundosInvestimentosCrcLancamento,
    ModeloPadraoCapital,
    RiscoMercadoLancamento,
    TesteAdequacaoPassivo,
)

router = APIRouter()


def _check(db: Session, competencia_id: int) -> Competencia:
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")
    return comp


# ---- Ativo Imobiliário ----
class AtivoImobiliarioIn(BaseModel):
    descricao: str
    valor_contabil: Decimal = Decimal("0")
    valor_mercado: Decimal = Decimal("0")


class AtivoImobiliarioOut(AtivoImobiliarioIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/ativo-imobiliario", response_model=list[AtivoImobiliarioOut])
def listar_ativo_imobiliario(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(AtivoImobiliarioLancamento).filter(
        AtivoImobiliarioLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/ativo-imobiliario", response_model=AtivoImobiliarioOut, status_code=201)
def criar_ativo_imobiliario(competencia_id: int, data: AtivoImobiliarioIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = AtivoImobiliarioLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Fluxo de Caixa ----
class FluxoCaixaIn(BaseModel):
    conta: str
    valor: Decimal = Decimal("0")


class FluxoCaixaOut(FluxoCaixaIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/fluxo-caixa", response_model=list[FluxoCaixaOut])
def listar_fluxo_caixa(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(FluxoCaixaLancamento).filter(
        FluxoCaixaLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/fluxo-caixa", response_model=FluxoCaixaOut, status_code=201)
def criar_fluxo_caixa(competencia_id: int, data: FluxoCaixaIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = FluxoCaixaLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Fundo Comum ----
class FundoComumIn(BaseModel):
    tipo: str
    valor: Decimal = Decimal("0")


class FundoComumOut(FundoComumIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/fundo-comum", response_model=list[FundoComumOut])
def listar_fundo_comum(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(FundoComumLancamento).filter(
        FundoComumLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/fundo-comum", response_model=FundoComumOut, status_code=201)
def criar_fundo_comum(competencia_id: int, data: FundoComumIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = FundoComumLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Teste de Adequação de Passivos ----
class TapIn(BaseModel):
    agregacao: str
    provisao_contabil: Decimal = Decimal("0")
    fluxo_estimado: Decimal = Decimal("0")
    insuficiencia: Decimal = Decimal("0")


class TapOut(TapIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/tap", response_model=list[TapOut])
def listar_tap(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(TesteAdequacaoPassivo).filter(
        TesteAdequacaoPassivo.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/tap", response_model=TapOut, status_code=201)
def criar_tap(competencia_id: int, data: TapIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = TesteAdequacaoPassivo(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Modelo Padrão Capital ----
class MpcIn(BaseModel):
    componente: str
    valor: Decimal = Decimal("0")


class MpcOut(MpcIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/modelo-padrao-capital", response_model=list[MpcOut])
def listar_mpc(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(ModeloPadraoCapital).filter(
        ModeloPadraoCapital.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/modelo-padrao-capital", response_model=MpcOut, status_code=201)
def criar_mpc(competencia_id: int, data: MpcIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = ModeloPadraoCapital(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- CRC Créditos/Débitos ----
class CrcP1In(BaseModel):
    movimentacao: str
    valor: Decimal = Decimal("0")


class CrcP1Out(CrcP1In):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/crc-creditos-debitos", response_model=list[CrcP1Out])
def listar_crc_p1(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(CreditosDebitosCrcLancamento).filter(
        CreditosDebitosCrcLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/crc-creditos-debitos", response_model=CrcP1Out, status_code=201)
def criar_crc_p1(competencia_id: int, data: CrcP1In, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = CreditosDebitosCrcLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- CRC Fundos de Investimentos ----
class CrcP2In(BaseModel):
    movimentacao: str
    quantidade: int = 0
    valor: Decimal = Decimal("0")


class CrcP2Out(CrcP2In):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/crc-fundos-investimentos", response_model=list[CrcP2Out])
def listar_crc_p2(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(FundosInvestimentosCrcLancamento).filter(
        FundosInvestimentosCrcLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/crc-fundos-investimentos", response_model=CrcP2Out, status_code=201)
def criar_crc_p2(competencia_id: int, data: CrcP2In, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = FundosInvestimentosCrcLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ---- Risco de Mercado ----
class RiscoMercadoIn(BaseModel):
    sinal: str
    indexador: str
    valor: Decimal = Decimal("0")
    duration: Decimal | None = None


class RiscoMercadoOut(RiscoMercadoIn):
    id: int
    competencia_id: int
    model_config = {"from_attributes": True}


@router.get("/{competencia_id}/risco-mercado", response_model=list[RiscoMercadoOut])
def listar_risco_mercado(competencia_id: int, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    return db.query(RiscoMercadoLancamento).filter(
        RiscoMercadoLancamento.competencia_id == competencia_id).all()


@router.post("/{competencia_id}/risco-mercado", response_model=RiscoMercadoOut, status_code=201)
def criar_risco_mercado(competencia_id: int, data: RiscoMercadoIn, db: Session = Depends(get_db)):
    _check(db, competencia_id)
    obj = RiscoMercadoLancamento(competencia_id=competencia_id, **data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj
