"""Modelo BalanceteLancamento."""
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class BalanceteLancamento(Base):
    __tablename__ = "balancete_lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencias.id"))
    conta_operadora_id: Mapped[int | None] = mapped_column(ForeignKey("contas_operadora.id"))
    conta_ans_codigo: Mapped[str] = mapped_column(String(20), index=True)
    saldo_inicial: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    debitos: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    creditos: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    saldo_final: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))

    competencia: Mapped["Competencia"] = relationship(back_populates="lancamentos_balancete")  # noqa: F821

    def __repr__(self) -> str:
        return f"<BalanceteLancamento conta={self.conta_ans_codigo} comp={self.competencia_id}>"
