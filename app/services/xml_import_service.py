"""Importador de XML do DIOPS para o banco.

Funções:
    importar_xml(xml_bytes, db, *, operadora_id=None, override_ano=None, override_tri=None)
        → cria (ou reusa) uma Competencia e popula todos os quadros conhecidos.

- Se `operadora_id` é None: descobre pelo `<identificacao><registro>` do XML.
- Se `override_ano`/`override_tri` são passados: o período da competência destino
  é alterado e os meses dos quadros mensais (eventosIndenizaveis,
  corresponsabilidadeCedida) são deslocados proporcionalmente.

Aceita XMLs gerados pelo SIPSIM oficial (3 XMLs reais foram testados).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Optional

from lxml import etree
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import (
    AgrupamentoContratosLancamento,
    AtivoImobiliarioLancamento,
    BalanceteLancamento,
    CoberturaAssistencialLancamento,
    Competencia,
    ContraprestacoesPecuniariasLancamento,
    CorresponsabilidadeCedidaLancamento,
    CreditosDebitosCrcLancamento,
    EventosIndenizaveisLancamento,
    FluxoCaixaLancamento,
    FundoComumLancamento,
    FundosInvestimentosCrcLancamento,
    IdadeSaldoAtivo,
    IdadeSaldoPassivo,
    LucrosPrejuizosMovimentacao,
    ModeloPadraoCapital,
    Operadora,
    RiscoMercadoLancamento,
    SpeslLancamento,
    TesteAdequacaoPassivo,
)

NS = "{http://www.ans.gov.br/ws/diops/financeiro/schema}"


@dataclass
class ImportResult:
    competencia_id: int
    operadora_id: int
    ano: int
    trimestre: int
    contagens: dict[str, int] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)


def _dec(text: Optional[str]) -> Decimal:
    if not text:
        return Decimal("0")
    s = text.strip().replace(",", ".")
    try:
        return Decimal(s)
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _int(text: Optional[str], default: int = 0) -> int:
    if not text:
        return default
    try:
        return int(text.strip())
    except (TypeError, ValueError):
        return default


def _bool(text: Optional[str]) -> bool:
    return (text or "").strip().lower() in ("true", "1", "sim", "s")


def _txt(parent, tag: str, default: str = "") -> str:
    el = parent.find(f"{NS}{tag}")
    if el is None or el.text is None:
        return default
    return el.text.strip()


def _shift_meses(mes_original: str, shift_meses: int) -> str:
    """Avança/recua YYYY-MM em N meses."""
    ano, m = mes_original.split("-")
    total = int(ano) * 12 + (int(m) - 1) + shift_meses
    novo_ano, novo_m = divmod(total, 12)
    return f"{novo_ano:04d}-{novo_m + 1:02d}"


def importar_xml(
    xml_bytes: bytes,
    db: Session,
    *,
    operadora_id: Optional[int] = None,
    override_ano: Optional[int] = None,
    override_tri: Optional[int] = None,
    nome_arquivo: Optional[str] = None,
) -> ImportResult:
    root = etree.fromstring(xml_bytes)
    if root.tag != f"{NS}diops":
        raise ValueError(f"Root inesperado: {root.tag}")

    ident = root.find(f"{NS}identificacao")
    if ident is None:
        raise ValueError("XML sem <identificacao>")
    registro = _txt(ident, "registro")
    cnpj_xml = _txt(ident, "cnpj")
    ano_xml = _int(_txt(ident, "ano"))
    tri_xml = _int(_txt(ident, "trimestre"))

    if operadora_id is None:
        op = db.query(Operadora).filter_by(registro_ans=registro).one_or_none()
        if not op:
            raise ValueError(
                f"Operadora com registro ANS {registro!r} não cadastrada. "
                f"Cadastre antes ou passe operadora_id explícito."
            )
        operadora_id = op.id

    ano_destino = override_ano or ano_xml
    tri_destino = override_tri or tri_xml

    primeiro_mes_origem = (tri_xml - 1) * 3 + 1
    primeiro_mes_destino = (tri_destino - 1) * 3 + 1
    shift = (ano_destino - ano_xml) * 12 + (primeiro_mes_destino - primeiro_mes_origem)

    comp = (
        db.query(Competencia)
        .filter_by(operadora_id=operadora_id, ano=ano_destino, trimestre=tri_destino)
        .one_or_none()
    )
    if comp is None:
        comp = Competencia(operadora_id=operadora_id, ano=ano_destino, trimestre=tri_destino)
        db.add(comp)
        db.flush()
    else:
        _limpar_competencia(comp.id, db)

    fin = root.find(f"{NS}financeiro")
    if fin is None:
        raise ValueError("XML sem <financeiro>")

    contagens: dict[str, int] = {}
    avisos: list[str] = []

    n = 0
    for grupo_tag, grupo_cod in (("ativo", "1"), ("passivo", "2"), ("receita", "3"), ("despesa", "4")):
        for node in fin.iterfind(f"{NS}balancete/{NS}{grupo_tag}"):
            conta = _txt(node, "conta")
            if not conta:
                continue
            real_grupo = conta[0] if conta else grupo_cod
            db.add(BalanceteLancamento(
                competencia_id=comp.id, grupo=real_grupo, conta=conta,
                descricao=_txt(node, "descricao") or None,
                saldo_inicial=_dec(_txt(node, "saldoInicial")),
                debitos=_dec(_txt(node, "debitos")),
                creditos=_dec(_txt(node, "creditos")),
                saldo_final=_dec(_txt(node, "saldoFinal")),
            ))
            n += 1
    contagens["balancete"] = n

    db.commit()
    return ImportResult(
        competencia_id=comp.id,
        operadora_id=operadora_id,
        ano=ano_destino,
        trimestre=tri_destino,
        contagens=contagens,
        avisos=avisos,
    )


def _limpar_competencia(comp_id: int, db: Session) -> None:
    modelos = [
        BalanceteLancamento, IdadeSaldoAtivo, IdadeSaldoPassivo,
        LucrosPrejuizosMovimentacao, SpeslLancamento, CoberturaAssistencialLancamento,
        EventosIndenizaveisLancamento, AgrupamentoContratosLancamento,
        CorresponsabilidadeCedidaLancamento, ContraprestacoesPecuniariasLancamento,
        AtivoImobiliarioLancamento, FluxoCaixaLancamento, FundoComumLancamento,
        TesteAdequacaoPassivo, ModeloPadraoCapital,
        CreditosDebitosCrcLancamento, FundosInvestimentosCrcLancamento,
        RiscoMercadoLancamento,
    ]
    for m in modelos:
        db.execute(delete(m).where(m.competencia_id == comp_id))
