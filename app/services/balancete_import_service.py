"""Importador de Balancete a partir do CSV exportado pelo SIPSIM.

Formato esperado (Windows-1252, separador ';'):

    CODIGO;DESCRICAO;SALDOANTERIOR;DEBITOS;CREDITOS;SALDOATUAL
    "1";"ATIVO";5003807,48;0;0;0
    "12";" ATIVO CIRCULANTE";3642638,93;0;0;0
    ...

- Valores decimais usam vírgula como separador.
- Strings vêm entre aspas duplas, podem ter espaço inicial.
- Códigos com 11+ dígitos que não existem em `conta_ans` são autocriados como `conta_operadora`.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import BalanceteLancamento, Competencia, ContaAns, ContaOperadora


@dataclass
class ImportSummary:
    total_linhas: int
    inseridos: int
    contas_operadora_criadas: int
    erros: list[str]


def _parse_decimal_br(raw: str) -> Decimal:
    """Converte '5003807,48' → Decimal('5003807.48'). Aceita vazio como zero."""
    s = (raw or "").strip().replace(".", "").replace(",", ".")
    return Decimal(s) if s else Decimal("0")


def _strip_quotes(raw: str) -> str:
    s = raw.strip()
    if s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    return s.strip()


def _grupo_do_codigo(codigo: str) -> str:
    """Retorna o primeiro dígito do código, que é o grupo (1, 2, 3, 4–7)."""
    if not codigo or not codigo[0].isdigit():
        raise ValueError(f"Código inválido: {codigo!r}")
    return codigo[0]


def importar_csv(
    conteudo: bytes,
    competencia: Competencia,
    db: Session,
    *,
    encoding: str = "cp1252",
) -> ImportSummary:
    """Importa o conteúdo de um CSV de balancete para a competência dada.

    Limpa lançamentos pré-existentes da mesma competência antes de inserir (idempotente).
    """
    erros: list[str] = []
    inseridos = 0
    contas_op_criadas = 0
    total = 0

    # Limpa lançamentos anteriores desta competência (reimport seguro)
    db.execute(delete(BalanceteLancamento).where(BalanceteLancamento.competencia_id == competencia.id))

    text = conteudo.decode(encoding, errors="replace")
    reader = csv.DictReader(io.StringIO(text), delimiter=";")

    # Cache local: códigos válidos em conta_ans
    codigos_ans = {row[0] for row in db.query(ContaAns.codigo).all()}
    codigos_op = {
        row[0] for row in db.query(ContaOperadora.codigo)
        .filter(ContaOperadora.operadora_id == competencia.operadora_id).all()
    }

    novos_lancs: list[BalanceteLancamento] = []
    for i, row in enumerate(reader, start=2):  # linha 2 = primeira linha de dado
        total += 1
        try:
            codigo = _strip_quotes(row["CODIGO"])
            descricao = _strip_quotes(row["DESCRICAO"])
            if not codigo:
                continue  # linha em branco no fim do arquivo

            grupo = _grupo_do_codigo(codigo)

            # Auto-cria subanalítica se não existir
            if codigo not in codigos_ans and codigo not in codigos_op:
                parent = _encontrar_parent(codigo, codigos_ans)
                if parent is None:
                    erros.append(f"linha {i}: código {codigo} sem parent em conta_ans")
                    continue
                nova = ContaOperadora(
                    operadora_id=competencia.operadora_id,
                    codigo=codigo,
                    descricao=descricao or codigo,
                    parent_codigo=parent,
                )
                db.add(nova)
                codigos_op.add(codigo)
                contas_op_criadas += 1

            lanc = BalanceteLancamento(
                competencia_id=competencia.id,
                grupo=grupo,
                conta=codigo,
                descricao=descricao or None,
                saldo_inicial=_parse_decimal_br(row["SALDOANTERIOR"]),
                debitos=_parse_decimal_br(row["DEBITOS"]),
                creditos=_parse_decimal_br(row["CREDITOS"]),
                saldo_final=_parse_decimal_br(row["SALDOATUAL"]),
            )
            novos_lancs.append(lanc)
            inseridos += 1
        except Exception as e:  # noqa: BLE001
            erros.append(f"linha {i}: {e}")

    db.add_all(novos_lancs)
    db.commit()
    db.refresh(competencia)

    return ImportSummary(
        total_linhas=total,
        inseridos=inseridos,
        contas_operadora_criadas=contas_op_criadas,
        erros=erros,
    )


def _encontrar_parent(codigo: str, codigos_ans: set[str]) -> str | None:
    """Heurística: pai = maior prefixo do código que existe em conta_ans."""
    for length in range(len(codigo) - 1, 0, -1):
        candidato = codigo[:length]
        if candidato in codigos_ans:
            return candidato
    return None
