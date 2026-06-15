"""Geração de template Excel multi-aba e importação de volta.

Cada aba representa um quadro do DIOPS. O cabeçalho fica em negrito,
células de valor são amarelas, células read-only/calculadas são cinza.
Importação é defensiva: lç só células com dado e ignora ordens diferentes.
"""
from __future__ import annotations

import io
from decimal import Decimal
from typing import Iterable

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import (
    AGRUPAMENTO_MOVIMENTACOES,
    AGRUPAMENTO_PLANOS,
    AgrupamentoContratosLancamento,
    ATIVO_ELEMENTOS,
    BalanceteLancamento,
    COBERTURA_ORIGENS,
    COBERTURA_PLANOS,
    COBERTURA_PROCEDIMENTOS,
    Competencia,
    CONTRAPRESTACOES_COBERTURAS,
    CONTRAPRESTACOES_LABELS,
    CONTRAPRESTACOES_PLANOS,
    CORRESP_LABELS,
    CORRESP_MOVIMENTACOES,
    CoberturaAssistencialLancamento,
    ContraprestacoesPecuniariasLancamento,
    CorresponsabilidadeCedidaLancamento,
    EVENTOS_LABELS,
    EVENTOS_SECOES,
    EventosIndenizaveisLancamento,
    FLUXO_CAIXA_CONTAS,
    FluxoCaixaLancamento,
    IdadeSaldoAtivo,
    IdadeSaldoPassivo,
    LUCROS_PREJUIZOS_CONTAS,
    LucrosPrejuizosMovimentacao,
    Operadora,
    PASSIVO_ELEMENTOS,
    SPESL_ATENDIMENTOS,
    SPESL_AVISOS,
    SPESL_CONTRATOS,
    SpeslLancamento,
    VENCIMENTOS_ATIVO,
    VENCIMENTOS_PASSIVO,
    VENCIMENTO_LABEL,
)

# Estilos
BOLD = Font(bold=True)
FILL_INPUT = PatternFill("solid", fgColor="FFFFE0")     # amarelo claro para input
FILL_HEADER = PatternFill("solid", fgColor="1B2D50")    # navy SBF
FILL_INFO = PatternFill("solid", fgColor="F0F1F4")      # cinza claro para info
FONT_HEADER = Font(bold=True, color="FFFFFF")
ALIGN_RIGHT = Alignment(horizontal="right")


def _autosize(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _hdr(ws, row: int, cols: list[str]) -> None:
    for i, c in enumerate(cols, start=1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER


def _meses_do_trimestre(ano: int, tri: int) -> list[str]:
    primeiro = (tri - 1) * 3 + 1
    return [f"{ano}-{primeiro + i:02d}" for i in range(3)]


# =============================================================================
# Geração do template
# =============================================================================

def gerar_template(operadora: Operadora, comp: Competencia, db: Session) -> bytes:
    """Gera um xlsx multi-aba com o estado atual dos quadros (placeholders + valores existentes)."""
    wb = Workbook()
    wb.remove(wb.active)

    _aba_identificacao(wb, operadora, comp)
    _aba_balancete(wb, comp, db)
    _aba_idade_saldo(wb, comp, db)
    _aba_lucros_prejuizos(wb, comp, db)
    _aba_spesl(wb, comp, db)
    _aba_cobertura(wb, comp, db)
    _aba_eventos(wb, comp, db)
    _aba_agrupamento(wb, comp, db)
    _aba_corresp_cedida(wb, comp, db)
    _aba_contraprestacoes(wb, comp, db)
    _aba_fluxo_caixa(wb, comp, db)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _aba_identificacao(wb, op: Operadora, comp: Competencia) -> None:
    ws = wb.create_sheet("Identificação")
    _autosize(ws, [22, 60])
    rows = [
        ("Operadora",     op.razao_social),
        ("Registro ANS",  op.registro_ans),
        ("CNPJ",          op.cnpj),
        ("Modalidade",    op.modalidade),
        ("Ano",           comp.ano),
        ("Trimestre",     comp.trimestre),
        ("",              ""),
        ("⚠ NÃO ALTERAR esta aba — usada como referência na importação.", ""),
    ]
    for i, (k, v) in enumerate(rows, start=1):
        ws.cell(row=i, column=1, value=k).font = BOLD
        ws.cell(row=i, column=2, value=v)


def _aba_balancete(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Balancete")
    _autosize(ws, [16, 60, 18, 18, 18, 18])
    _hdr(ws, 1, ["CÓDIGO", "DESCRIÇÃO", "SALDOANTERIOR", "DEBITOS", "CREDITOS", "SALDOATUAL"])
    lancs = (db.query(BalanceteLancamento)
             .filter_by(competencia_id=comp.id)
             .order_by(BalanceteLancamento.conta).all())
    for i, l in enumerate(lancs, start=2):
        ws.cell(row=i, column=1, value=l.conta)
        ws.cell(row=i, column=2, value=l.descricao or "")
        for j, attr in enumerate(("saldo_inicial", "debitos", "creditos", "saldo_final"), start=3):
            c = ws.cell(row=i, column=j, value=float(getattr(l, attr)))
            c.alignment = ALIGN_RIGHT
            c.fill = FILL_INPUT


def _aba_idade_saldo(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Idade Saldos")
    _autosize(ws, [40] + [16] * 6)

    # PASSIVO
    ws.cell(row=1, column=1, value="PASSIVO — distribuição por vencimento").font = BOLD
    _hdr(ws, 2, ["Linha"] + [VENCIMENTO_LABEL[v] for v in VENCIMENTOS_PASSIVO])
    passivos = {p.vencimento: p for p in db.query(IdadeSaldoPassivo).filter_by(competencia_id=comp.id).all()}
    for i, (db_attr, xml_name) in enumerate(PASSIVO_ELEMENTOS, start=3):
        ws.cell(row=i, column=1, value=xml_name).font = BOLD
        for j, v in enumerate(VENCIMENTOS_PASSIVO, start=2):
            p = passivos.get(v)
            c = ws.cell(row=i, column=j, value=float(getattr(p, db_attr)) if p else 0.0)
            c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT

    start_a = len(PASSIVO_ELEMENTOS) + 5
    ws.cell(row=start_a, column=1, value="ATIVO — distribuição por vencimento").font = BOLD
    _hdr(ws, start_a + 1, ["Linha"] + [VENCIMENTO_LABEL[v] for v in VENCIMENTOS_ATIVO])
    ativos = {a.vencimento: a for a in db.query(IdadeSaldoAtivo).filter_by(competencia_id=comp.id).all()}
    for i, (db_attr, xml_name) in enumerate(ATIVO_ELEMENTOS, start=start_a + 2):
        ws.cell(row=i, column=1, value=xml_name).font = BOLD
        for j, v in enumerate(VENCIMENTOS_ATIVO, start=2):
            a = ativos.get(v)
            c = ws.cell(row=i, column=j, value=float(getattr(a, db_attr)) if a else 0.0)
            c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT


def _aba_lucros_prejuizos(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Lucros e Prejuízos")
    _autosize(ws, [10, 60, 18])
    _hdr(ws, 1, ["Conta", "Descrição", "Valor (R$)"])
    valores = {m.conta: m.valor for m in db.query(LucrosPrejuizosMovimentacao).filter_by(competencia_id=comp.id).all()}
    for i, (conta, label) in enumerate(LUCROS_PREJUIZOS_CONTAS, start=2):
        ws.cell(row=i, column=1, value=conta)
        ws.cell(row=i, column=2, value=label)
        c = ws.cell(row=i, column=3, value=float(valores.get(conta, 0)))
        c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT


def _aba_spesl(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("SPESL")
    _autosize(ws, [10, 10, 18, 18])
    _hdr(ws, 1, ["Contrato", "Aviso", "Atendimento", "Valor"])
    existentes = {(l.contrato, l.aviso, l.atendimento): l.valor
                  for l in db.query(SpeslLancamento).filter_by(competencia_id=comp.id).all()}
    r = 2
    for c, _ in SPESL_CONTRATOS:
        for a, _ in SPESL_AVISOS:
            for at, _ in SPESL_ATENDIMENTOS:
                ws.cell(row=r, column=1, value=c)
                ws.cell(row=r, column=2, value=a)
                ws.cell(row=r, column=3, value=at)
                cell = ws.cell(row=r, column=4, value=float(existentes.get((c, a, at), 0)))
                cell.alignment = ALIGN_RIGHT; cell.fill = FILL_INPUT
                r += 1


def _aba_cobertura(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Cobertura Assistencial")
    _autosize(ws, [10, 14, 14, 18])
    _hdr(ws, 1, ["Plano", "Procedimento", "Origem", "Valor"])
    existentes = {(l.plano, l.procedimento, l.origem): l.valor
                  for l in db.query(CoberturaAssistencialLancamento).filter_by(competencia_id=comp.id).all()}
    r = 2
    for p, _ in COBERTURA_PLANOS:
        for proc, _ in COBERTURA_PROCEDIMENTOS:
            for o, _ in COBERTURA_ORIGENS:
                ws.cell(row=r, column=1, value=p)
                ws.cell(row=r, column=2, value=proc)
                ws.cell(row=r, column=3, value=o)
                cell = ws.cell(row=r, column=4, value=float(existentes.get((p, proc, o), 0)))
                cell.alignment = ALIGN_RIGHT; cell.fill = FILL_INPUT
                r += 1


def _aba_eventos(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Eventos Indenizáveis")
    meses = _meses_do_trimestre(comp.ano, comp.trimestre)
    _autosize(ws, [40, 8] + [16] * len(meses))
    existentes = {(l.mes, l.movimentacao): l.valor
                  for l in db.query(EventosIndenizaveisLancamento).filter_by(competencia_id=comp.id).all()}
    _hdr(ws, 1, ["Referência", "Código"] + meses)
    r = 2
    for secao_titulo, movs in EVENTOS_SECOES:
        ws.cell(row=r, column=1, value=secao_titulo).font = BOLD
        ws.cell(row=r, column=1).fill = FILL_INFO
        r += 1
        for mov in movs:
            ws.cell(row=r, column=1, value=EVENTOS_LABELS[mov])
            ws.cell(row=r, column=2, value=mov)
            for j, mes in enumerate(meses, start=3):
                c = ws.cell(row=r, column=j, value=float(existentes.get((mes, mov), 0)))
                c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT
            r += 1


def _aba_agrupamento(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Agrupamento Contratos")
    _autosize(ws, [10, 14, 18, 18, 18])
    _hdr(ws, 1, ["Plano", "Movimentação", "Contra Emitida", "Corresp Cedida", "Eventos Conhecidos"])
    existentes = {(l.plano, l.movimentacao): l
                  for l in db.query(AgrupamentoContratosLancamento).filter_by(competencia_id=comp.id).all()}
    r = 2
    for p, _ in AGRUPAMENTO_PLANOS:
        for mov, _ in AGRUPAMENTO_MOVIMENTACOES:
            l = existentes.get((p, mov))
            ws.cell(row=r, column=1, value=p)
            ws.cell(row=r, column=2, value=mov)
            for j, attr in enumerate(("contra_emitida", "corresp_cedida", "eventos_conhecidos"), start=3):
                c = ws.cell(row=r, column=j, value=float(getattr(l, attr)) if l else 0.0)
                c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT
            r += 1


def _aba_corresp_cedida(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Corresp Cedida")
    meses = _meses_do_trimestre(comp.ano, comp.trimestre)
    _autosize(ws, [30, 8] + [16] * len(meses))
    _hdr(ws, 1, ["Referência", "Código"] + meses)
    existentes = {(l.mes, l.movimentacao): l.valor
                  for l in db.query(CorresponsabilidadeCedidaLancamento).filter_by(competencia_id=comp.id).all()}
    for i, mov in enumerate(CORDESP_MOVIMENTACOES, start=2):
        ws.cell(row=i, column=1, value=CORDESP_LABELS[mov])
        ws.cell(row=i, column=2, value=mov)
        for j, mes in enumerate(meses, start=3):
            c = ws.cell(row=i, column=j, value=float(existentes.get((mes, mov), 0)))
            c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT


def _aba_contraprestacoes(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Contraprestações Pecuniárias")
    _autosize(ws, [10, 8, 30, 16, 16, 16, 16])
    _hdr(ws, 1, ["Plano", "Cobertura", "Descrição",
                 "V. Emitido Líquido", "V. Recebido", "V. Vencido", "V. a Vencer"])
    existentes = y(l.plano, l.cobertura): l
                  for l in db.query(ContraprestacoesPecuniariasLancamento).filter_by(competencia_id=comp.id).all()}
    r = 2
    for p, _ in CONTRAPRESTACOES_PLANOS:
        for cob in CONTRAPRESTACOES_COBERTURAS:
            l = existentes.get((p, cob))
            ws.cell(row=r, column=1, value=p)
            ws.cell(row=r, column=2, value=cob)
            ws.cell(row=r, column=3, value=CONTRAPRESTACOES_LABELS[cob])
            for j, attr in enumerate(
                ("valor_liquido", "valor_recebido", "valor_vencido", "valor_vencer"), start=4,
            ):
                c = ws.cell(row=r, column=j, value=float(getattr(l, attr)) if l else 0.0)
                c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT
            r += 1


def _aba_fluxo_caixa(wb, comp: Competencia, db: Session) -> None:
    ws = wb.create_sheet("Fluxo de Caixa")
    _autosize(ws, [10, 70, 18])
    _hdr(ws, 1, ["Conta", "Descrição", "Valor"])
    valores = {l.conta: l.valor for l in db.query(FluxoCaixaLancamento).filter_by(competencia_id=comp.id).all()}
    for i, (cod, label) in enumerate(FLUXO_CAIXA_CONTAS, start=2):
        ws.cell(row=i, column=1, value=cod)
        ws.cell(row=i, column=2, value=label)
        c = ws.cell(row=i, column=3, value=float(valores.get(cod, 0)))
        c.alignment = ALIGN_RIGHT; c.fill = FILL_INPUT


# =============================================================================
# Importação
# =============================================================================

def _to_dec(v) -> Decimal:
    if v is None or v == "":
        return Decimal("0")
    s = str(v).strip().replace(".", "").replace(",", ".") if isinstance(v, str) else str(v)
    try:
        return Decimal(s)
    except Exception:
        return Decimal("0")


def importar(conteudo: bytes, comp: Competencia, db: Session) -> dict:
    """Lê o xlsx e popula TODOS os quadros que ele encontrar.

    Aba ausente ou vazia é simplesmente ignorada. Retorna sumário por aba.
    """
    wb = load_workbook(io.BytesIO(conteudo), read_only=False, data_only=True)
    abas = wb.sheetnames
    resumo: dict[str, int] = {}

    handlers: list[tuple[str, callable]] = [
        ("Balancete",                _imp_balancete),
        ("Idade Saldos",             _imp_idade_saldo),
        ("Lucros e Prejuízos",       _imp_lucros_prejuizos),
        ("SPESL",                    _imp_spesl),
        ("Cobertura Assistencial",   _imp_cobertura),
        ("Eventos Indenizáveis",     _imp_eventos),
        ("Agrupamento Contratos",    _imp_agrupamento),
        ("Corresp Cedida",           _imp_corresp_cedida),
        ("Contraprestações Pecuniárias", _imp_contraprestacoes),
        ("Fluxo de Caixa",           _imp_fluxo_caixa),
    ]

    for aba_nome, handler in handlers:
        if aba_nome in abas:
            n = handler(wb[aba_nome], comp, db)
            resumo[aba_nome] = n

    db.commit()
    return resumo


def _imp_balancete(ws, comp, db) -> int:
    db.execute(delete(BalanceteLancamento).where(BalanceteLancamento.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        codigo = str(row[0]).strip()
        if not codigo or not codigo[0].isdigit():
            continue
        db.add(BalanceteLancamento(
            competencia_id=comp.id, conta=codigo, grupo=codigo[0],
            descricao=str(row[1]).strip() if row[1] else None,
            saldo_inicial=_to_dec(row[2]),
            debitos=_to_dec(row[3]),
            creditos=_to_dec(row[4]),
            saldo_final=_to_dec(row[5]),
        ))
        n += 1
    return n


def _imp_idade_saldo(ws, comp, db) -> int:
    db.execute(delete(IdadeSaldoPassivo).where(IdadeSaldoPassivo.competencia_id == comp.id))
    db.execute(delete(IdadeSaldoAtivo).where(IdadeSaldoAtivo.competencia_id == comp.id))
    # Lê pela ordem fixa do template
    # Passivo começa na linha 3, ATIVO_ELEMENTOS linhas depois
    n = 0
    # Passivo
    for i, (db_attr, _xml) in enumerate(PASSIVO_ELEMENTOS):
        row_idx = 3 + i  # linha começa em 3
        # registros por vencimento serão criados lazy
        for j, venc in enumerate(VENCIMENTOS_PASSIVO):
            val = _to_dec(ws.cell(row=row_idx, column=2 + j).value)
            if val == 0:
                continue
            registro = (db.query(IdadeSaldoPassivo)
                        .filter_by(competencia_id=comp.id, vencimento=venc).one_or_none())
            if not registro:
                registro = IdadeSaldoPassivo(competencia_id=comp.id, vencimento=venc)
                db.add(registro); db.flush()
            setattr(registro, db_attr, val)
            n += 1
    # Ativo (começa após PASSIVO_ELEMENTOS + 4 linhas de gap/header)
    start_a_data = len(PASSIVO_ELEMENTOS) + 5 + 1  # +1 = primeira data depois do header
    for i, (db_attr, _xml) in enumerate(ATIVO_ELEMENTOS):
        row_idx = start_a_data + 1 + i  # +1 do header
        for j, venc in enumerate(VENCIMENTOS_ATIVO):
            val = _to_dec(ws.cell(row=row_idx, column=2 + j).value)
            if val == 0:
                continue
            registro = (db.query(IdadeSaldoAtivo)
                        .filter_by(competencia_id=comp.id, vencimento=venc).one_or_none())
            if not registro:
                registro = IdadeSaldoAtivo(competencia_id=comp.id, vencimento=venc)
                db.add(registro); db.flush()
            setattr(registro, db_attr, val)
            n += 1
    return n


def _imp_lucros_prejuizos(ws, comp, db) -> int:
    db.execute(delete(LucrosPrejuizosMovimentacao).where(LucrosPrejuizosMovimentacao.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue
        try:
            conta = int(row[0])
        except (ValueError, TypeError):
            continue
        val = _to_dec(row[2] if len(row) > 2 else 0)
        if val == 0:
            continue
        db.add(LucrosPrejuizosMovimentacao(competencia_id=comp.id, conta=conta, valor=val))
        n += 1
    return n


def _imp_spesl(ws, comp, db) -> int:
    db.execute(delete(SpeslLancamento).where(SpeslLancamento.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None: continue
        contrato, aviso, atend = str(row[0]).strip(), str(row[1]).strip(), str(row[2]).strip()
        val = _to_dec(row[3] if len(row) > 3 else 0)
        if val == 0: continue
        db.add(SpeslLancamento(competencia_id=comp.id, contrato=contrato, aviso=aviso, atendimento=atend, valor=val))
        n += 1
    return n


def _imp_cobertura(ws, comp, db) -> int:
    db.execute(delete(CoberturaAssistencialLancamento).where(CoberturaAssistencialLancamento.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None: continue
        try:
            plano = str(row[0]).strip()
            proc = int(row[1])
            orig = int(row[2])
        except (ValueError, TypeError):
            continue
        val = _to_dec(row[3] if len(row) > 3 else 0)
        if val == 0: continue
        db.add(CoberturaAssistencialLancamento(
            competencia_id=comp.id, plano=plano, procedimento=proc, origem=orig, valor=val,
        ))
        n += 1
    return n


def _imp_eventos(ws, comp, db) -> int:
    db.execute(delete(EventosIndenizaveisLancamento).where(EventosIndenizaveisLancamento.competencia_id == comp.id))
    meses = _meses_do_trimestre(comp.ano, comp.trimestre)
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[1] is None: continue
        try:
            mov = int(row[1])
        except (ValueError, TypeError):
            continue
        for i, mes in enumerate(meses):
            val = _to_dec(row[2 + i] if len(row) > 2 + i else 0)
            if val == 0: continue
            db.add(EventosIndenizaveisLancamento(
                competencia_id=comp.id, mes=mes, movimentacao=mov, valor=val,
            ))
            n += 1
    return n


def _imp_agrupamento(ws, comp, db) -> int:
    db.execute(delete(AgrupamentoContratosLancamento).where(AgrupamentoContratosLancamento.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None: continue
        try:
            plano = str(row[0]).strip()
            mov = int(row[1])
        except (ValueError, TypeError):
            continue
        db.add(AgrupamentoContratosLancamento(
            competencia_id=comp.id, plano=plano, movimentacao=mov,
            contra_emitida=_to_dec(row[2] if len(row) > 2 else 0),
            corresp_cedida=_to_dec(row[3] if len(row) > 3 else 0),
            eventos_conhecidos=_to_dec(row[4] if len(row) > 4 else 0),
        ))
        n += 1
    return n


def _imp_corresp_cedida(ws, comp, db) -> int:
    db.execute(delete(CorresponsabilidadeCedidaLancamento).where(CorresponsabilidadeCedidaLancamento.competencia_id == comp.id))
    meses = _meses_do_trimestre(comp.ano, comp.trimestre)
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[1] is None: continue
        try:
            mov = int(row[1])
        except (ValueError, TypeError):
            continue
        for i, mes in enumerate(meses):
            val = _to_dec(row[2 + i] if len(row) > 2 + i else 0)
            if val == 0: continue
            db.add(CorresponsabilidadeCedidaLancamento(
                competencia_id=comp.id, mes=mes, movimentacao=mov, valor=val,
            ))
            n += 1
    return n


def _imp_contraprestacoes(ws, comp, db) -> int:
    db.execute(delete(ContraprestacoesPecuniariasLancamento).where(ContraprestacoesPecuniariasLancamento.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None: continue
        try:
            plano = str(row[0]).strip()
            cob = int(row[1])
        except (ValueError, TypeError):
            continue
        vl, vr, vv, vp = (_to_dec(row[i] if len(row) > i else 0) for i in (3, 4, 5, 6))
        if vl == vr == vv == vp == 0: continue
        db.add(ContraprestacoesPecuniariasLancamento(
            competencia_id=comp.id, plano=plano, cobertura=cob,
            valor_liquido=vl, valor_recebido=vr, valor_vencido=vv, valor_vencer=vp,
        ))
        n += 1
    return n


def _imp_fluxo_caixa(ws, comp, db) -> int:
    db.execute(delete(FluxoCaixaLancamento).where(FluxoCaixaLancamento.competencia_id == comp.id))
    n = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None: continue
        cod = str(row[0]).strip()
        val = _to_dec(row[2] if len(row) > 2 else 0)
        db.add(FluxoCaixaLancamento(competencia_id=comp.id, conta=cod, valor=val))
        n += 1
    return n
