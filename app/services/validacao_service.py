"""Validação cruzada entre quadros do DIOPS.

Inspirada na tela "Validação do preenchimento das Planilhas" do SIPSIM:
compara totais dos quadros auxiliares (Idade Saldos, Contraprestações, etc.)
contra valores correspondentes no Balancete e regras contábeis básicas.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    BalanceteLancamento,
    Competencia,
    ContraprestacoesPecuniariasLancamento,
    IdadeSaldoAtivo,
    IdadeSaldoPassivo,
)


@dataclass
class CheckResult:
    nome: str
    descricao: str
    esperado: Decimal
    encontrado: Decimal
    delta: Decimal
    ok: bool
    severidade: str  # "ok" | "alerta" | "erro"


def _to_dec(v) -> Decimal:
    return Decimal(str(v or 0))


def _bate(a: Decimal, b: Decimal, tolerancia: Decimal = Decimal("0.01")) -> bool:
    return abs(a - b) <= tolerancia


def soma_balancete_conta(db: Session, comp_id: int, conta_prefix: str, grupo: str) -> Decimal:
    """Soma saldo_final de contas analíticas (sem filhas) que começam com conta_prefix."""
    rows = (
        db.query(BalanceteLancamento.conta, BalanceteLancamento.saldo_final)
        .filter(
            BalanceteLancamento.competencia_id == comp_id,
            BalanceteLancamento.grupo == grupo,
            BalanceteLancamento.conta.like(f"{conta_prefix}%"),
        )
        .all()
    )
    if not rows:
        return Decimal("0")
    # Pega só analíticas (códigos que não são prefixos de outros nesta lista)
    codigos = {r.conta for r in rows}
    analiticas = [r for r in rows if not any(
        outra != r.conta and outra.startswith(r.conta) for outra in codigos
    )]
    return sum((_to_dec(r.saldo_final) for r in analiticas), Decimal("0"))


def validar(comp: Competencia, db: Session) -> list[CheckResult]:
    """Roda os checks de coerência. Retorna lista ordenada de resultados."""
    checks: list[CheckResult] = []

    # =================================================================
    # 1. Balancete: Σ Ativo (analíticas) == Σ Passivo (analíticas)
    # =================================================================
    total_ativo = soma_balancete_conta(db, comp.id, "1", "1")
    total_passivo = soma_balancete_conta(db, comp.id, "2", "2")
    checks.append(CheckResult(
        nome="Balancete: ATIVO = PASSIVO",
        descricao="Σ Saldo Final Ativo analíticas deve igualar Σ Saldo Final Passivo analíticas (regra contábil).",
        esperado=total_passivo, encontrado=total_ativo,
        delta=total_ativo - total_passivo,
        ok=_bate(total_ativo, total_passivo),
        severidade="erro" if not _bate(total_ativo, total_passivo) else "ok",
    ))

    # =================================================================
    # 2. Idade Saldos Passivo: cada linha tem Σ por categoria == conta correspondente
    # Mapeamento (label tela → atributo model → conta ANS prefix usado para somar):
    # =================================================================
    passivos = db.query(IdadeSaldoPassivo).filter_by(competencia_id=comp.id).all()
    def soma_attr(rows, attr: str) -> Decimal:
        return sum((_to_dec(getattr(r, attr)) for r in rows), Decimal("0"))

    if passivos:
        # Mapeamentos conta_prefix conhecidos do plano ANS (origem: análise dos XMLs reais)
        for attr, label_quadro, conta_prefix in [
            ("eventos", "Eventos/Sinistros a Liquidar", "2111111"),    # Provisão Eventos Sinistros Liquidar
            ("titulosencargos", "Tributos e Encargos a Recolher", "2113"),  # Tributos
            ("comercial", "Comercialização sobre Operações", "21142"),
        ]:
            quadro_total = soma_attr(passivos, attr)
            balancete_total = soma_balancete_conta(db, comp.id, conta_prefix, "2")
            ok = _bate(quadro_total, balancete_total)
            checks.append(CheckResult(
                nome=f"Idade Saldos Passivo · {label_quadro}",
                descricao=f"Σ por vencimento do quadro Idade Saldos deve bater com soma da conta {conta_prefix}* no Balancete.",
                esperado=balancete_total, encontrado=quadro_total,
                delta=quadro_total - balancete_total,
                ok=ok,
                severidade="ok" if ok else ("alerta" if balancete_total == 0 or quadro_total == 0 else "erro"),
            ))

    # =================================================================
    # 3. Idade Saldos Ativo: cada linha vs balancete
    # =================================================================
    ativos = db.query(IdadeSaldoAtivo).filter_by(competencia_id=comp.id).all()
    if ativos:
        for attr, label_quadro, conta_prefix in [
            ("individual_pre", "A receber Pln Ind/Fam Preço Pré", "12161"),
            ("individual_pos", "A receber Pln Ind/Fam Preço Pós", "12162"),
            ("coletivo_pre",   "A receber Pln Coletivos Pré",     "12163"),
            ("coletivo_pos",   "A receber Pln Coletivos Pós",     "12164"),
        ]:
            quadro_total = soma_attr(ativos, attr)
            balancete_total = soma_balancete_conta(db, comp.id, conta_prefix, "1")
            ok = _bate(quadro_total, balancete_total)
            checks.append(CheckResult(
                nome=f"Idade Saldos Ativo · {label_quadro}",
                descricao=f"Σ por vencimento do quadro deve bater com {conta_prefix}* do Balancete.",
                esperado=balancete_total, encontrado=quadro_total,
                delta=quadro_total - balancete_total,
                ok=ok,
                severidade="ok" if ok else ("alerta" if balancete_total == 0 or quadro_total == 0 else "erro"),
            ))

    # =================================================================
    # 4. Contraprestações Pecuniárias: por linha, ValorLíquido == Recebido + Vencido + AVencer
    # =================================================================
    contraps = db.query(ContraprestacoesPecuniariasLancamento).filter_by(competencia_id=comp.id).all()
    if contraps:
        erros_cp = []
        for c in contraps:
            soma = _to_dec(c.valor_recebido) + _to_dec(c.valor_vencido) + _to_dec(c.valor_vencer)
            if not _bate(_to_dec(c.valor_liquido), soma):
                erros_cp.append((c.plano, c.cobertura, c.valor_liquido, soma))
        ok = not erros_cp
        checks.append(CheckResult(
            nome="Contraprestações: Valor Líquido = Recebido + Vencido + A Vencer",
            descricao=(
                "Regra do XSD/SIPSIM: Valor Emitido Líquido deve igualar a soma das parcelas. "
                + (f"{len(erros_cp)} linha(s) com divergência." if erros_cp else "Todas as linhas conferem.")
            ),
            esperado=Decimal("0"), encontrado=Decimal(len(erros_cp)),
            delta=Decimal(len(erros_cp)),
            ok=ok,
            severidade="ok" if ok else "erro",
        ))

    # =================================================================
    # 5. Balancete: Σ Receita >= 0, Σ Despesa >= 0 (sanity)
    # =================================================================
    total_receita = soma_balancete_conta(db, comp.id, "3", "3")
    total_despesa = sum(
        (soma_balancete_conta(db, comp.id, g, g) for g in ("4", "5", "6", "7")),
        Decimal("0"),
    )
    checks.append(CheckResult(
        nome="Balancete: Receita ≥ 0",
        descricao="Soma dos saldos finais das receitas (analíticas).",
        esperado=Decimal("0"), encontrado=total_receita,
        delta=Decimal("0"),
        ok=total_receita >= 0,
        severidade="ok" if total_receita >= 0 else "alerta",
    ))
    checks.append(CheckResult(
        nome="Balancete: Despesa ≥ 0",
        descricao="Soma dos saldos finais das despesas (analíticas).",
        esperado=Decimal("0"), encontrado=total_despesa,
        delta=Decimal("0"),
        ok=total_despesa >= 0,
        severidade="ok" if total_despesa >= 0 else "alerta",
    ))

    return checks


def resumo(checks: list[CheckResult]) -> dict:
    """Sumário com contagens por severidade."""
    return {
        "total": len(checks),
        "ok": sum(1 for c in checks if c.ok),
        "alerta": sum(1 for c in checks if c.severidade == "alerta"),
        "erro": sum(1 for c in checks if c.severidade == "erro" and not c.ok),
    }
