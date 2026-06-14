"""Modelos e constantes para os Quadros Core (seção 3.2)."""
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# --- SPESL (3.2.1) ---
SPESL_CONTRATOS = ["individual_familiar", "coletivo_empresarial", "coletivo_por_adesao"]
SPESL_AVISOS = ["novos", "reavisados", "cancelados"]
SPESL_ATENDIMENTOS = ["ambulatorial", "hospitalar", "odontologico", "outros"]

# --- Cobertura Assistencial (3.2.2) ---
COBERTURA_PLANOS = ["individual_familiar", "coletivo_empresarial", "coletivo_por_adesao", "total"]
COBERTURA_PROCEDIMENTOS = ["consultas", "exames", "terapias", "internacoes", "outros"]
COBERTURA_ORIGENS = ["propria", "terceiros", "total"]

# --- Agrupamento de Contratos (3.2.3) ---
AGRUPAMENTO_PLANOS = ["individual_familiar", "coletivo_empresarial", "coletivo_por_adesao"]
AGRUPAMENTO_MOVIMENTACOES = ["ativos_inicio", "novos", "cancelados", "ativos_fim"]

# --- Eventos Indenizáveis (3.2.4) ---
EVENTOS_SECOES = ["ambulatorial", "hospitalar", "odontologico", "outros"]
EVENTOS_MOVIMENTACOES = ["avisos_periodo", "pagamentos_periodo", "provisao_ibnr_fim"]
EVENTOS_LABELS: dict[str, str] = {
    "ambulatorial": "Ambulatorial",
    "hospitalar": "Hospitalar",
    "odontologico": "Odontológico",
    "outros": "Outros",
}

# --- Corresponsabilidade Cedida (3.2.5) ---
CORRESP_MOVIMENTACOES = ["premio_cedido", "sinistro_recuperado", "resultado_cessao"]
CORRESP_LABELS: dict[str, str] = {
    "premio_cedido": "Prêmio Cedido",
    "sinistro_recuperado": "Sinistro Recuperado",
    "resultado_cessao": "Resultado de Cessão",
}

# --- Contraprestações Pecuniárias (3.2.6) ---
CONTRAPRESTACOES_PLANOS = ["individual_familiar", "coletivo_empresarial", "coletivo_por_adesao"]
CONTRAPRESTACOES_COBERTURAS = ["medico_hospitalar", "odontologico", "total"]
CONTRAPRESTACOES_LABELS: dict[str, str] = {
    "individual_familiar": "Individual/Familiar",
    "coletivo_empresarial": "Coletivo Empresarial",
    "coletivo_por_adesao": "Coletivo por Adesão",
}


class SpeslLancamento(Base):
    __tablename__ = "spesl_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    tipo_contrato: Mapped[str] = mapped_column(String(40))
    aviso: Mapped[str] = mapped_column(String(30))
    atendimento: Mapped[str] = mapped_column(String(30))
    quantidade: Mapped[int] = mapped_column(Integer, default=0)
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class CoberturaAssistencialLancamento(Base):
    __tablename__ = "cobertura_assistencial_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    plano: Mapped[str] = mapped_column(String(40))
    procedimento: Mapped[str] = mapped_column(String(40))
    origem: Mapped[str] = mapped_column(String(20))
    quantidade: Mapped[int] = mapped_column(Integer, default=0)
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class AgrupamentoContratosLancamento(Base):
    __tablename__ = "agrupamento_contratos_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    plano: Mapped[str] = mapped_column(String(40))
    movimentacao: Mapped[str] = mapped_column(String(30))
    quantidade: Mapped[int] = mapped_column(Integer, default=0)


class EventosIndenizaveisLancamento(Base):
    __tablename__ = "eventos_indenizaveis_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    secao: Mapped[str] = mapped_column(String(30))
    movimentacao: Mapped[str] = mapped_column(String(30))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class CorresponsabilidadeCedidaLancamento(Base):
    __tablename__ = "corresponsabilidade_cedida_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    movimentacao: Mapped[str] = mapped_column(String(30))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class ContraprestacoesPecuniariasLancamento(Base):
    __tablename__ = "contraprestacoes_pecuniarias_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    plano: Mapped[str] = mapped_column(String(40))
    cobertura: Mapped[str] = mapped_column(String(30))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
