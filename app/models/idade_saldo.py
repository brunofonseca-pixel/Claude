"""Modelos e constantes para Idade do Saldo (quadros 3.1.2 e 3.1.3)."""
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# Vencimentos conforme layout ANS
VENCIMENTOS = [
    "a_vencer_30",
    "a_vencer_31_60",
    "a_vencer_61_90",
    "a_vencer_91_180",
    "a_vencer_181_360",
    "a_vencer_acima_360",
    "vencido_1_30",
    "vencido_31_60",
    "vencido_61_90",
    "vencido_91_180",
    "vencido_181_360",
    "vencido_acima_360",
]

VENCIMENTOS_ATIVO = VENCIMENTOS
VENCIMENTOS_PASSIVO = VENCIMENTOS

VENCIMENTO_LABEL: dict[str, str] = {
    "a_vencer_30": "A Vencer até 30 dias",
    "a_vencer_31_60": "A Vencer 31-60 dias",
    "a_vencer_61_90": "A Vencer 61-90 dias",
    "a_vencer_91_180": "A Vencer 91-180 dias",
    "a_vencer_181_360": "A Vencer 181-360 dias",
    "a_vencer_acima_360": "A Vencer acima 360 dias",
    "vencido_1_30": "Vencido 1-30 dias",
    "vencido_31_60": "Vencido 31-60 dias",
    "vencido_61_90": "Vencido 61-90 dias",
    "vencido_91_180": "Vencido 91-180 dias",
    "vencido_181_360": "Vencido 181-360 dias",
    "vencido_acima_360": "Vencido acima 360 dias",
}

ATIVO_ELEMENTOS = [
    "disponivel",
    "aplicacoes_financeiras",
    "creditos_operacoes",
    "outros_creditos",
    "estoques",
    "outros_ativos",
]

PASSIVO_ELEMENTOS = [
    "fornecedores",
    "obrigacoes_trabalhistas",
    "obrigacoes_tributarias",
    "provisoes_tecnicas",
    "outros_passivos",
]


class IdadeSaldoAtivo(Base):
    __tablename__ = "idade_saldo_ativo"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    elemento: Mapped[str] = mapped_column(String(50))
    vencimento: Mapped[str] = mapped_column(String(30))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))


class IdadeSaldoPassivo(Base):
    __tablename__ = "idade_saldo_passivo"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    elemento: Mapped[str] = mapped_column(String(50))
    vencimento: Mapped[str] = mapped_column(String(30))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
