"""Serviço de importação de planilhas Excel."""
import io
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy.orm import Session

from app.models.balancete import BalanceteLancamento
from app.models.competencia import Competencia


def _to_decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError):
        return Decimal("0")


def importar_balancete_excel(db: Session, competencia_id: int, conteudo: bytes) -> int:
    """
    Importa o balancete de uma planilha Excel.
    Espera uma aba 'Balancete' com colunas:
    conta_ans_codigo, saldo_inicial, debitos, creditos, saldo_final
    Retorna a quantidade de lançamentos importados.
    """
    try:
        import pandas as pd  # type: ignore
    except ImportError as exc:
        raise RuntimeError("pandas não instalado") from exc

    comp = db.get(Competencia, competencia_id)
    if comp is None:
        raise ValueError(f"Competência {competencia_id} não encontrada")

    df = pd.read_excel(io.BytesIO(conteudo), sheet_name="Balancete")

    # Remover lançamentos anteriores
    db.query(BalanceteLancamento).filter(
        BalanceteLancamento.competencia_id == competencia_id
    ).delete()

    count = 0
    for _, row in df.iterrows():
        lanc = BalanceteLancamento(
            competencia_id=competencia_id,
            conta_ans_codigo=str(row.get("conta_ans_codigo", "")),
            saldo_inicial=_to_decimal(row.get("saldo_inicial", 0)),
            debitos=_to_decimal(row.get("debitos", 0)),
            creditos=_to_decimal(row.get("creditos", 0)),
            saldo_final=_to_decimal(row.get("saldo_final", 0)),
        )
        db.add(lanc)
        count += 1

    db.commit()
    return count
