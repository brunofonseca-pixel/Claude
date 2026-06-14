"""Modelo Competencia (período de apuração)."""
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Competencia(Base):
    __tablename__ = "competencias"
    __table_args__ = (UniqueConstraint("operadora_id", "ano", "mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    operadora_id: Mapped[int] = mapped_column(ForeignKey("operadoras.id"))
    ano: Mapped[int]
    mes: Mapped[int]
    status: Mapped[str] = mapped_column(String(20), default="rascunho")
    # rascunho | validado | transmitido

    operadora: Mapped["Operadora"] = relationship(back_populates="competencias")  # noqa: F821

    lancamentos_balancete: Mapped[list["BalanceteLancamento"]] = relationship(  # noqa: F821
        back_populates="competencia", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Competencia {self.ano}/{self.mes:02d} op={self.operadora_id}>"
