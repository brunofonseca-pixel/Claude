"""Modelos e constantes para Quadros Opcionais (seção 3.3)."""
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# --- Fluxo de Caixa (3.3.1) ---
FLUXO_CAIXA_CONTAS = [
    "recebimentos_operacionais",
    "pagamentos_operacionais",
    "fluxo_operacional",
    "investimentos",
    "financiamentos",
    "variacao_caixa",
    "saldo_inicial_caixa",
    "saldo_final_caixa",
]

# --- Teste de Adequação de Passivos (3.3.2) ---
TAP_AGREGACOES = ["individual", "coletivo", "total"]

# --- Fundos Comuns (3.3.3) ---
FUNDOS_COMUNS_TIPOS = ["fundo_saude", "fundo_odontologico", "outros"]

# --- CRC Parte 1 e 2 (3.3.4 / 3.3.5) ---
CRC_P1_MOVIMENTACOES = ["saldo_inicial", "constituicao", "reversao", "utilizacao", "saldo_final"]
CRC_P2_MOVIMENTACOES = ["premio_retido", "sinistro_retido", "resultado_retencao"]

# --- Risco de Mercado (3.3.6) ---
RISCO_TP_SINAL = ["ativo", "passivo"]
RISCO_TP_INDEXADOR = ["prefixado", "ipca", "igpm", "selic", "cambio", "outros"]


class AtivoImobiliarioLancamento(Base):
    __tablename__ = "ativo_imobiliario_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    descricao: Mapped[str] = mapped_column(String(200))
    valor_contabil: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    valor_mercado: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class FluxoCaixaLancamento(Base):
    __tablename__ = "fluxo_caixa_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    conta: Mapped[str] = mapped_column(String(60))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class FundoComumLancamento(Base):
    __tablename__ = "fundo_comum_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(40))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class TesteAdequacaoPassivo(Base):
    __tablename__ = "teste_adequacao_passivo"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    agregacao: Mapped[str] = mapped_column(String(20))
    provisao_contabil: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    fluxo_estimado: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    insuficiencia: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class ModeloPadraoCapital(Base):
    __tablename__ = "modelo_padrao_capital"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    componente: Mapped[str] = mapped_column(String(80))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class CreditosDebitosCrcLancamento(Base):
    __tablename__ = "creditos_debitos_crc_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    movimentacao: Mapped[str] = mapped_column(String(40))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class FundosInvestimentosCrcLancamento(Base):
    __tablename__ = "fundos_investimentos_crc_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    movimentacao: Mapped[str] = mapped_column(String(40))
    quantidade: Mapped[int] = mapped_column(Integer, default=0)
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class RiscoMercadoLancamento(Base):
    __tablename__ = "risco_mercado_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    sinal: Mapped[str] = mapped_column(String(10))
    indexador: Mapped[str] = mapped_column(String(20))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    duration: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
