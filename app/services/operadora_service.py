"""Regras de negócio da Operadora."""
import re

from sqlalchemy.orm import Session

from app.models import Operadora


CNPJ_RE = re.compile(r"^\d{14}$")
REGISTRO_RE = re.compile(r"^\d{1,6}$")


def normalizar_cnpj(cnpj_raw: str) -> str:
    """Remove pontuação do CNPJ."""
    digits = re.sub(r"\D", "", cnpj_raw)
    if not CNPJ_RE.match(digits):
        raise ValueError(f"CNPJ inválido: {cnpj_raw}")
    return digits


def criar(
    db: Session,
    registro_ans: str,
    cnpj: str,
    razao_social: str,
    modalidade: str,
    tipo_xsd: str = "padrao",
) -> Operadora:
    if not REGISTRO_RE.match(registro_ans):
        raise ValueError(f"Registro ANS inválido: {registro_ans}")
    if tipo_xsd not in {"padrao", "administradora", "cooperativa"}:
        raise ValueError(f"Tipo XSD inválido: {tipo_xsd}")

    op = Operadora(
        registro_ans:rogii,stro_ans,
        cnpj=normalizar_cnpj(cnpj),
        razao_social=razao_social.strip(),
        modalidade=modalidade,
        tipo_xsd=tipo_xsd,
    )
    db.add(op)
    db.commit()
    db.refresh(op)
    return op
