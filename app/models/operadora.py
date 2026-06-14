"""Modelo Operadora."""
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Operadora(Base):
    __tablename__ = "operadoras"

    id: Mapped[int] = mapped_column(primary_key=True)
    registro_ans: Mapped[str] = mapped_column(String(6), unique=True, index=True)
    razao_social: Mapped[str] = mapped_column(String(200))
    cnpj: Mapped[str | None] = mapped_column(String(14))

    competencias: Mapped[list["Competencia"]] = relationship(back_populates="operadora")  # noqa: F821

    def __repr__(self) -> str:
        return f"<Operadora {self.registro_ans} {self.razao_social}>"
