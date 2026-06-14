"""Modelos de Contas ANS e Operadora."""
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class ContaAns(Base):
    __tablename__ = "contas_ans"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    descricao: Mapped[str] = mapped_column(String(500))
    nivel: Mapped[int] = mapped_column(Integer)
    natureza: Mapped[str | None] = mapped_column(String(1))  # D / C

    contas_operadora: Mapped[list["ContaOperadora"]] = relationship(back_populates="conta_ans")

    def __repr__(self) -> str:
        return f"<ContaAns {self.codigo}>"


class ContaOperadora(Base):
    __tablename__ = "contas_operadora"

    id: Mapped[int] = mapped_column(primary_key=True)
    operadora_id: Mapped[int] = mapped_column(ForeignKey("operadoras.id"))
    conta_ans_id: Mapped[int] = mapped_column(ForeignKey("contas_ans.id"))
    codigo_proprio: Mapped[str] = mapped_column(String(50))
    descricao: Mapped[str | None] = mapped_column(String(500))

    operadora: Mapped["Operadora"] = relationship()  # noqa: F821
    conta_ans: Mapped["ContaAns"] = relationship(back_populates="contas_operadora")

    def __repr__(self) -> str:
        return f"<ContaOperadora {self.codigo_proprio}>"
