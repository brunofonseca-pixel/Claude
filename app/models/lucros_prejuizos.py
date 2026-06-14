"""Modelo LucrosPrejuizosMovimentacao (quadro 3.1.4)."""
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

LUCROS_PREJUIZOS_CONTAS = [
    "lucro_liquido",
    "dividendos_declarados",
    "juros_capital_proprio",
    "outras_distribuicoes",
    "incorporacao_reservas",
    "absorcao_prejuizos",
    "outras_movimentacoes",
]


class LucrosPrejuizosMovimentacao(Base):
    __tablename__ = "lucros_prejuizos_movimentacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"), index=True)
    conta: Mapped[str] = mapped_column(String(60))
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
