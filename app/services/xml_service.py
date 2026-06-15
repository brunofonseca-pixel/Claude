"""Geração e validação do XML do DIOPS contra o XSD oficial da ANS."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import xmlschema
from lxml import etree
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    ATIVO_ELEMENTOS,
    AgrupamentoContratosLancamento,
    BalanceteLancamento,
    CoberturaAssistencialLancamento,
    Competencia,
    ContraprestacoesPecuniariasLancamento,
    CorresponsabilidadeCedidaLancamento,
    EventosIndenizaveisLancamento,
    IdadeSaldoAtivo,
    IdadeSaldoPassivo,
    LucrosPrejuizosMovimentacao,
    Operadora,
    PASSIVO_ELEMENTOS,
    SpeslLancamento,
    VENCIMENTOS_ATIVO,
    VENCIMENTOS_PASSIVO,
    # 3.3 opcionais
    AtivoImobiliarioLancamento,
    CreditosDebitosCrcLancamento,
    FLUXO_CAIXA_CONTAS,
    FluxoCaixaLancamento,
    FundoComumLancamento,
    FundosInvestimentosCrcLancamento,
    ModeloPadraoCapital,
    RiscoMercadlLancamento,
    TesteAdequacaoPassivo,
)

NS = "http://www.ans.gov.br/ws/diops/financeiro/schema"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"


def _to_str(v: Decimal | int | str) -> str:
    """Formata Decimal para a representação aceita pelo XSD (sem separador de milhar)."""
    if isinstance(v, Decimal):
        # Strip trailing zeros após o ponto, mantendo até 2 casas
        return f"{v:.2f}"
    return str(v)


def gerar(operadora: Operadora, comp: Competencia, db: Session) -> bytes:
    """Constrói o XML como bytes (sem validar ainda)."""
    nsmap = {None: NS, "xsi": XSI_NS}
    diops = etree.Element(f"{{{NS}}}diops", nsmap=nsmap)
    diops.set(
        f"{{{XSI_NS}}}schemaLocation",
        f"{NS} http://www.ans.gov.br/padroes/diops/2026/schemas/Diops2026.xsd",
    )

    # Identificacao
    ident = etree.SubElement(diops, f"{{{NS}}}identificacao")
    etree.SubElement(ident, f"{{{NS}}}registro").text = operadora.registro_ans
    etree.SubElement(ident, f"{{{NS}}}cnpj").text = operadora.cnpj
    etree.SubElement(ident, f"{{{NS}}}ano").text = str(comp.ano)
    etree.SubElement(ident, f"{{{NS}}}trimestre").text = str(comp.trimestre)

    # Financeiro tipo "padrao"
    financeiro = etree.SubElement(diops, f"{{{NS}}}financeiro")
    financeiro.set(f"{{{XSI_NS}}}type", operadora.tipo_xsd)

    # Balancete
    balancete = etree.SubElement(financeiro, f"{{{NS}}}balancete")
    lancs = (
        db.query(BalanceteLancamento)
        .filter(BalanceteLancamento.competencia_id == comp.id)
        .order_by(BalanceteLancamento.grupo, BalanceteLancamento.conta)
        .all()
    )
    grupo_to_tag = {"1": "ativo", "2": "passivo", "3": "receita", "4": "despesa", "5": "despesa", "6": "despesa", "7": "despesa"}
    for l in lancs:
        tag = grupo_to_tag[l.grupo]
        node = etree.SubElement(balancete, f"{{{NS}}}{tag}")
        etree.SubElement(node, f"{{{NS}}}conta").text = l.conta
        etree.SubElement(node, f"{{{NS}}}saldoInicial").text = _to_str(l.saldo_inicial)
        etree.SubElement(node, f"{{{NS}}}debitos").text = _to_str(l.debitos)
        etree.SubElement(node, f"{{{NS}}}creditos").text = _to_str(l.creditos)
        etree.SubElement(node, f"{{{NS}}}saldoFinal").text = _to_str(l.saldo_final)
        # XSD restringe descricao a maxLength=80; opcional → emitir só se houver E couber
        if l.descricao and len(l.descricao) <= 80:
            etree.SubElement(node, f"{{{NS}}}descricao").text = l.descricao

    # ORDEM DO XSD `financeiro` (tipo padrao):
    #   balancete, ativoGarantidor?, fluxoCaixa?, idadeSaldo, lucrosPrejuizos,
    #   saldoProvEventosSinistrosLiq, coberturaAssistencial, eventosIndenizaveis,
    #   agrupamentoContratos, fundosComuns?, corresponsabilidadeCedida,
    #   contraprestacoesPecuniarias, testeAdequacaoPassivo?, modeloPadraoCapital?,
    #   creditosDebitosCRC?, fundosInvestimentosCRC?, quadroRiscoMercado?

    _gerar_ativo_garantidor(financeiro, comp, db)            # opt — emite só se houver
    _gerar_fluxo_caixa(financeiro, comp, db)                 # opt — mas 33 valores fixos quando emite
    _gerar_idade_saldo(financeiro, comp, db)
    _gerar_lucros_prejuizos(financeiro, comp, db)
    _gerar_spesl(financeiro, comp, db)
    _gerar_cobertura_assistencial(financeiro, comp, db)
    _gerar_eventos_indenizaveis(financeiro, comp, db)
    _gerar_agrupamento_contratos(financeiro, comp, db)
    _gerar_fundos_comuns(financeiro, comp, db)               # opt
    _gerar_corresponsabilidade_cedida(financeiro, comp, db)
    _gerar_contraprestacoes_pecuniarias(financeiro, comp, db)
    _gerar_tap(financeiro, comp, db)                         # opt
    _gerar_modelo_padrao_capital(financeiro, comp, db)       # opt
    _gerar_creditos_debitos_crc(financeiro, comp, db)        # opt
    _gerar_fundos_investimentos_crc(financeiro, comp, db)    # opt
    _gerar_risco_mercado(financeiro, comp, db)               # opt

    return etree.tostring(diops, xml_declaration=True, encoding="UTF-8", standalone=False)


def _gerar_idade_saldo(financeiro, comp: Competencia, db: Session) -> None:
    idade = etree.SubElement(financeiro, f"{{{NS}}}idadeSaldo")

    # Passivo — buscar todos, garantir 6 buckets (default zero)
    passivos = {
        p.vencimento: p
        for p in db.query(IdadeSaldoPassivo).filter_by(competencia_id=comp.id).all()
    }
    for venc in VENCIMENTOS_PASSIVO:
        node = etree.SubElement(idade, f"{{{NS}}}passivo")
        etree.SubElement(node, f"{{{NS}}}vencimento").text = str(venc)
        p = passivos.get(venc)
        for db_attr, xml_name in PASSIVO_ELEMENTOS:
            valor = getattr(p, db_attr) if p else Decimal("0")
            etree.SubElement(node, f"{{{NS}}}{xml_name}").text = _to_str(valor)

    # Ativo — enum diferente do passivo (sem 120, com 400=PPSC)
    ativos = {
        a.vencimento: a
        for a in db.query(IdadeSaldoAtivo).filter_by(competencia_id=comp.id).all()
    }
    for venc in VENCIMENTOS_ATIVO:
        node = etree.SubElement(idade, f"{{{NS}}}ativo")
        etree.SubElement(node, f"{{{NS}}}vencimento").text = str(venc)
        a = ativos.get(venc)
        for db_attr, xml_name in ATIVO_ELEMENTOS:
            valor = getattr(a, db_attr) if a else Decimal("0")
            etree.SubElement(node, f"{{{NS}}}{xml_name}").text = _to_str(valor)


def _gerar_lucros_prejuizos(financeiro, comp: Competencia, db: Session) -> None:
    """Exatamente 7 movimentações (códigos 1, 2, 3, 5, 6, 7, 8)."""
    lp = etree.SubElement(financeiro, f"{{{NS}}}lucrosPrejuizos")
    movimentos = {
        m.conta: m
        for m in db.query(LucrosPrejuizosMovimentacao).filter_by(competencia_id=comp.id).all()
    }
    for conta in (1, 2, 3, 5, 6, 7, 8):
        node = etree.SubElement(lp, f"{{{NS}}}movimentacao")
        etree.SubElement(node, f"{{{NS}}}conta").text = str(conta)
        valor = movimentos[conta].valor if conta in movimentos else Decimal("0")
        etree.SubElement(node, f"{{{NS}}}valor").text = _to_str(valor)


# =========================================================================
# Sprint 3.2 — geradores dos 6 quadros core
# =========================================================================

def _gerar_spesl(financeiro, comp: Competencia, db: Session) -> None:
    """1..18 lançamentos: contrato (PRE/POS) × aviso (EVA/EVE/EVP) × atendimento (PSUS/PCPO/PCAO)."""
    raiz = etree.SubElement(financeiro, f"{{{NS}}}saldoProvEventosSinistrosLiq")
    lancs = (
        db.query(SpeslLancamento)
        .filter_by(competencia_id=comp.id)
        .order_by(SpeslLancamento.contrato, SpeslLancamento.aviso, SpeslLancamento.atendimento)
        .all()
    )
    # Se vazio, gera um placeholder mínimo (PRE/EVA/PSUS valor 0) — XSD exige ≥1
    if not lancs:
        node = etree.SubElement(raiz, f"{{{NS}}}lancSaldoProvEventosSinistrosLiq")
        etree.SubElement(node, f"{{{NS}}}contrato").text = "PRE"
        etree.SubElement(node, f"{{{NS}}}aviso").text = "EVA"
        etree.SubElement(node, f"{{{NS}}}atendimento").text = "PSUS"
        etree.SubElement(node, f"{{{NS}}}valor").text = "0"
        return
    for l in lancs:
        node = etree.SubElement(raiz, f"{{{NS}}}lancSaldoProvEventosSinistrosLiq")
        etree.SubElement(node, f"{{{NS}}}contrato").text = l.contrato
        etree.SubElement(node, f"{{{NS}}}aviso").text = l.aviso
        etree.SubElement(node, f"{{{NS}}}atendimento").text = l.atendimento
        etree.SubElement(node, f"{{{NS}}}valor").text = _to_str(l.valor)


def _gerar_cobertura_assistencial(financeiro, comp: Competencia, db: Session) -> None:
    """N lançamentos: plano × procedimento × origem → valor."""
    raiz = etree.SubElement(financeiro, f"{{{NS}}}coberturaAssistencial")
    lancs = (
        db.query(CoberturaAssistencialLancamento)
        .filter_by(competencia_id=comp.id)
        .order_by(
            CoberturaAssistencialLancamento.plano,
            CoberturaAssistencialLancamento.procedimento,
            CoberturaAssistencialLancamento.origem,
        )
        .all()
    )
    if not lancs:
        # XSD exige ≥1 — placeholder zerado
        node = etree.SubElement(raiz, f"{{{NS}}}lancCoberturaAssistencial")
        etree.SubElement(node, f"{{{NS}}}plano").text = "IFAL"
        etree.SubElement(node, f"{{{NS}}}procedimento").text = "0"
        etree.SubElement(node, f"{{{NS}}}origem").text = "0"
        etree.SubElement(node, f"{{{NS}}}valor").text = "0"
        return
    for l in lancs:
        node = etree.SubElement(raiz, f"{{{NS}}}lancCoberturaAssistencial")
        etree.SubElement(node, f"{{{NS}}}plano").text = l.plano
        etree.SubElement(node, f"{{{NS}}}procedimento").text = str(l.procedimento)
        etree.SubElement(node, f"{{{NS}}}origem").text = str(l.origem)
        etree.SubElement(node, f"{{{NS}}}valor").text = _to_str(l.valor)


def _gerar_agrupamento_contratos(financeiro, comp: Competencia, db: Session) -> None:
    """EXATAMENTE 4 lançamentos: 2 planos × 2 movimentações."""
    raiz = etree.SubElement(financeiro, f"{{{NS}}}agrupamentoContratos")
    existentes = {
        (l.plano, l.movimentacao): l
        for l in db.query(AgrupamentoContratosLancamento).filter_by(competencia_id=comp.id).all()
    }
    for plano in ("PLA", "PCE"):
        for mov in (80, 81):
            l = existentes.get((plano, mov))
            node = etree.SubElement(raiz, f"{{{NS}}}lancAgrupamentoContratos")
            etree.SubElement(node, f"{{{NS}}}plano").text = plano
            etree.SubElement(node, f"{{{NS}}}movimentacao").text = str(mov)
            etree.SubElement(node, f"{{{NS}}}contraEmitida").text = _to_str(l.contra_emitida if l else Decimal("0"))
            etree.SubElement(node, f"{{{NS}}}correspCedida").text = _to_str(l.corresp_cedida if l else Decimal("0"))
            etree.SubElement(node, f"{{{NS}}}eventosConhecidos").text = _to_str(l.eventos_conhecidos if l else Decimal("0"))


def _gerar_eventos_indenizaveis(financeiro, comp: Competencia, db: Session) -> None:
    """3..36 meses; cada mes tem 1..43 prePagamento (movimentação + valor)."""
    raiz = etree.SubElement(financeiro, f"{{{NS}}}eventosIndenizaveis")
    lancs = (
        db.query(EventosIndenizaveisLancamento)
        .filter_by(competencia_id=comp.id)
        .order_by(EventosIndenizaveisLancamento.mes, EventosIndenizaveisLancamento.movimentacao)
        .all()
    )
    # Agrupar por mês
    from collections import defaultdict
    por_mes: dict[str, list[EventosIndenizaveisLancamento]] = defaultdict(list)
    for l in lancs:
        por_mes[l.mes].append(l)

    if not por_mes:
        # Placeholder: 3 meses do trimestre × 1 prePagamento mínimo (movimentação 33, valor 0)
        meses = _meses_do_trimestre(comp.ano, comp.trimestre)
        for mes in meses:
            node = etree.SubElement(raiz, f"{{{NS}}}lancEventosIndenizaveis")
            etree.SubElement(node, f"{{{NS}}}mes").text = mes
            pp = etree.SubElement(node, f"{{{NS}}}prePagamento")
            etree.SubElement(pp, f"{{{NS}}}movimentacao").text = "33"
            etree.SubElement(pp, f"{{{NS}}}valor").text = "0"
        return

    for mes in sorted(por_mes):
        node = etree.SubElement(raiz, f"{{{NS}}}lancEventosIndenizaveis")
        etree.SubElement(node, f"{{{NS}}}mes").text = mes
        for l in por_mes[mes]:
            pp = etree.SubElement(node, f"{{{NS}}}prePagamento")
            etree.SubElement(pp, f"{{{NS}}}movimentacao").text = str(l.movimentacao)
            etree.SubElement(pp, f"{{{NS}}}valor").text = _to_str(l.valor)


def _gerar_corresponsabilidade_cedida(financeiro, comp: Competencia, db: Session) -> None:
    """3..36 meses; cada mes tem 1..14 prePagamento (movimentação 33-46 + valor)."""
    raiz = etree.SubElement(financeiro, f"{{{NS}}}corresponsabilidadeCedida")
    lancs = (
        db.query(CorresponsabilidadeCedidaLancamento)
        .filter_by(competencia_id=comp.id)
        .order_by(CorresponsabilidadeCedidaLancamento.mes, CorresponsabilidadeCedidaLancamento.movimentacao)
        .all()
    )
    from collections import defaultdict
    por_mes: dict[str, list[CorresponsabilidadeCedidaLancamento]] = defaultdict(list)
    for l in lancs:
        por_mes[l.mes].append(l)

    if not por_mes:
        meses = _meses_do_trimestre(comp.ano, comp.trimestre)
        for mes in meses:
            node = etree.SubElement(raiz, f"{{{NS}}}lancCorresponsabilidadeCedida")
            etree.SubElement(node, f"{{{NS}}}mes").text = mes
            pp = etree.SubElement(node, f"{{{NS}}}prePagamento")
            etree.SubElement(pp, f"{{{NS}}}movimentacao").text = "33"
            etree.SubElement(pp, f"{{{NS}}}valor").text = "0"
        return

    for mes in sorted(por_mes):
        node = etree.SubElement(raiz, f"{{{NS}}}lancCorresponsabilidadeCedida")
        etree.SubElement(node, f"{{{NS}}}mes").text = mes
        for l in por_mes[mes]:
            pp = etree.SubElement(node, f"{{{NS}}}prePagamento")
            etree.SubElement(pp, f"{{{NS}}}movimentacao").text = str(l.movimentacao)
            etree.SubElement(pp, f"{{{NS}}}valor").text = _to_str(l.valor)


def _gerar_contraprestacoes_pecuniarias(financeiro, comp: Competencia, db: Session) -> None:
    """1..130 lançamentos: plano (PIF/PCJ) × cobertura (84-116)."""
    raiz = etree.SubElement(financeiro, f"{{{NS}}}contraprestacoesPecuniarias")
    lancs = (
        db.query(ContraprestacoesPecuniariasLancamento)
        .filter_by(competencia_id=comp.id)
        .order_by(
            ContraprestacoesPecuniariasLancamento.plano,
            ContraprestacoesPecuniariasLancamento.cobertura,
        )
        .all()
    )
    if not lancs:
        # XSD exige ≥1 — placeholder
        node = etree.SubElement(raiz, f"{{{NS}}}lancContraprestacoesPecuniarias")
        etree.SubElement(node, f"{{{NS}}}plano").text = "PIF"
        etree.SubElement(node, f"{{{NS}}}cobertura").text = "84"
        for tag in ("valorLiquido", "valorRecebido", "valorVencido", "valorVencer"):
            etree.SubElement(node, f"{{{NS}}}{tag}").text = "0"
        return
    for l in lancs:
        node = etree.SubElement(raiz, f"{{{NS}}}lancContraprestacoesPecuniarias")
        etree.SubElement(node, f"{{{NS}}}plano").text = l.plano
        etree.SubElement(node, f"{{{NS}}}cobertura").text = str(l.cobertura)
        etree.SubElement(node, f"{{{NS}}}valorLiquido").text = _to_str(l.valor_liquido)
        etree.SubElement(node, f"{{{NS}}}valorRecebido").text = _to_str(l.valor_recebido)
        etree.SubElement(node, f"{{{NS}}}valorVencido").text = _to_str(l.valor_vencido)
        etree.SubElement(node, f"{{{NS}}}valorVencer").text = _to_str(l.valor_vencer)


def _meses_do_trimestre(ano: int, trimestre: int) -> list[str]:
    """Retorna a lista YYYY-MM dos 3 meses do trimestre dado."""
    primeiro_mes = (trimestre - 1) * 3 + 1
    return [f"{ano}-{primeiro_mes + i:02d}" for i in range(3)]


# =========================================================================
# Sprint 3.3 — 8 quadros opcionais
# =========================================================================

def _gerar_ativo_garantidor(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. Lista de imóveis (RGI + valores)."""
    lancs = db.query(AtivoImobiliarioLancamento).filter_by(competencia_id=comp.id).all()
    raiz = etree.SubElement(financeiro, f"{{{NS}}}ativoGarantidor")
    for l in lancs:
        node = etree.SubElement(raiz, f"{{{NS}}}ativoImobiliario")
        etree.SubElement(node, f"{{{NS}}}rgi").text = l.rgi
        etree.SubElement(node, f"{{{NS}}}redePropria").text = "true" if l.rede_propria else "false"
        etree.SubElement(node, f"{{{NS}}}assistencial").text = "true" if l.assistencial else "false"
        etree.SubElement(node, f"{{{NS}}}valorContabil").text = _to_str(l.valor_contabil)


def _gerar_fluxo_caixa(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. EXATAMENTE 33 lançamentos quando emitido. Só emite se ao menos um valor existe."""
    lancs = {l.conta: l.valor for l in db.query(FluxoCaixaLancamento).filter_by(competencia_id=comp.id).all()}
    if not lancs:
        return  # opcional — não emite
    raiz = etree.SubElement(financeiro, f"{{{NS}}}fluxoCaixa")
    for conta, _label in FLUXO_CAIXA_CONTAS:
        node = etree.SubElement(raiz, f"{{{NS}}}lancamento")
        etree.SubElement(node, f"{{{NS}}}conta").text = conta
        etree.SubElement(node, f"{{{NS}}}valor").text = _to_str(lancs.get(conta, Decimal("0")))


def _gerar_fundos_comuns(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. Lista de programas/fundos."""
    lancs = db.query(FundoComumLancamento).filter_by(competencia_id=comp.id).all()
    raiz = etree.SubElement(financeiro, f"{{{NS}}}fundosComuns")
    for l in lancs:
        # XSD usa lancFundosComunsComParticipacao (FCP) ou lancFundosComunsAdmOperadora (FCA),
        # ambos extensions de lancFundosComuns. O nome do elemento no instance es "lancFundosComuns"
        # com xsi:type — mas como o XSD declara só lancFundosComuns no elemento pai,
        # usamos esse nome e emitimos o campo extra do tipo correto.
        node = etree.SubElement(raiz, f"{{{NS}}}lancFundosComuns")
        node.set(f"{{{XSI_NS}}}type", "lancFundosComunsAdmOperadora" if l.part_fundo == "FCA"
                 else "lancFundosComunsComParticipacao")
        etree.SubElement(node, f"{{{NS}}}partFundo").text = l.part_fundo
        etree.SubElement(node, f"{{{NS}}}programaFundo").text = l.programa_fundo
        etree.SubElement(node, f"{{{NS}}}saldoCredor").text = _to_str(l.saldo_credor)
        etree.SubElement(node, f"{{{NS}}}saldoDevedor").text = _to_str(l.saldo_devedor)
        if l.part_fundo == "FCA" and l.registro_ans:
            etree.SubElement(node, f"{{{NS}}}registroAns").text = l.registro_ans
        elif l.part_fundo == "FCP" and l.reg_ans_cnpj:
            etree.SubElement(node, f"{{{NS}}}regANSCnpj").text = l.reg_ans_cnpj


def _gerar_tap(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. EXATAMENTE 4 lançamentos quando emitido."""
    lancs = {l.tipo_agregacao: l for l in db.query(TesteAdequacaoPassivo).filter_by(competencia_id=comp.id).all()}
    if not lancs:
        return
    raiz = etree.SubElement(financeiro, f"{{{NS}}}testeAdequacaoPassivo")
    for tipo in ("CID", "CAD", "CEM", "CAP"):
        l = lancs.get(tipo)
        node = etree.SubElement(raiz, f"{{{NS}}}lancTesteAdequacaoPassivo")
        etree.SubElement(node, f"{{{NS}}tipoAgregacaoContratos").text = tipo
        etree.SubElement(node, f"{{{NS}}}ajusteTabuaBiometrica").text = "true" if (l and l.ajuste_tabua_biometrica) else "false"
        etree.SubElement(node, f"{{{NS}}}percentTxCancContratos").text = str(l.percent_tx_canc_contratos if l else 0)
        etree.SubElement(node, f"{{{NS}}}percentInflacaoMedica").text = str(l.percent_inflacao_medica if l else 0)
        etree.SubElement(node, f"{{{NS}}}percentReajPlanoInd").text = str(l.percent_reaj_plano_ind if l else 0)
        etree.SubElement(node, f"{{{NS}}}percentReajPlanoCol").text = str(l.percent_reaj_plano_col if l else 0)
        etree.SubElement(node, f"{{{NS}}utilizacaoFaixaEtaria").text = "true" if (l and l.utilizacao_faixa_etaria) else "false"
        etree.SubElement(node, f"{{{NS}}}metodoInterpolacao").text = (l.metodo_interpolacao if l else "")
        etree.SubElement(node, f"{{{NS}}valorEstFluxoCaixa").text = _to_str(l.valor_est_fluxo_caixa if l else Decimal("0"))


def _gerar_modelo_padrao_capital(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. EXATAMENTE 1 lançamento (6 campos)."""
    mpc = db.query(ModeloPadraoCapital).filter_by(competencia_id=comp.id).one_or_none()
    if not mpc:
        return
    raiz = etree.SubElement(financeiro, f"{{{NS}}}modeloPadraoCapital")
    node = etree.SubElement(raiz, f"{{{NS}}}lancModeloPadraoCapital")
    etree.SubElement(node, f"{{{NS}}}contrapBenefRemissaoTemp").text = _to_str(mpc.contrap_benef_remissao_temp)
    etree.SubElement(node, f"{{{NS}}}contrapBenefRemissaoVital").text = _to_str(mpc.contrap_benef_remissao_vital)
    etree.SubElement(node, f"{{{NS}}}benefRemissaoTemp").text = str(mpc.benef_remissao_temp)
    etree.SubElement(node, f"{{{NS}}}benefRemissaoVital").text = str(mpc.benef_remissao_vital)
    etree.SubElement(node, f"{{{NS}}}despBenefRemissaoTemp").text = _to_str(mpc.desp_benef_remissao_temp)
    etree.SubElement(node, f"{{{NS}}}despBenefRemissaoVital").text = _to_str(mpc.desp_benef_remissao_vital)


def _gerar_creditos_debitos_crc(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. Agrupado por operadora; cada operadora tem N movimentações."""
    from collections import defaultdict
    lancs = db.query(CreditosDebitosCrcLancamento).filter_by(competencia_id=comp.id).all()
    if not lancs:
        return
    por_op: dict[str, list[CreditosDebitosCrcLancamento]] = defaultdict(list)
    for l in lancs:
        por_op[l.operadora_registro].append(l)

    raiz = etree.SubElement(financeiro, f"{{{NS}}}creditosDebitosCRC")
    for op_reg in sorted(por_op):
        op_node = etree.SubElement(raiz, f"{{{NS}}}lancOperadoraCreditosDebitosCRC")
        etree.SubElement(op_node, f"{{{NS}}}operadora").text = op_reg
        for l in por_op[op_reg]:
            mov_node = etree.SubElement(op_node, f"{{{NS}}}lancCreditosDebitosCRC")
            etree.SubElement(mov_node, f"{{{NS}}}movimentacao").text = l.movimentacao
            etree.SubElement(mov_node, f"{{{NS}}}valor").text = _to_str(l.valor)


def _gerar_fundos_investimentos_crc(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. EXATAMENTE 5 lançamentos quando emitido."""
    lancs = {l.movimentacao: l.valor for l in db.query(FundosInvestimentosCrcLancamento).filter_by(competencia_id=comp.id).all()}
    if not lancs:
        return
    raiz = etree.SubElement(financeiro, f"{{{NS}}}fundosInvestimentosCRC")
    for mov in ("CAMPO1", "CAMPO2", "CAMPO3", "CAMPO4", "CAMPO5"):
        node = etree.SubElement(raiz, f"{{{NS}}}lancFundosInvestimentosCRC")
        etree.SubElement(node, f"{{{NS}}}movimentacao").text = mov
        etree.SubElement(node, f"{{{NS}}}valor").text = _to_str(lancs.get(mov, Decimal("0")))


def _gerar_risco_mercado(financeiro, comp: Competencia, db: Session) -> None:
    """Opcional. 1..N lançamentos."""
    lancs = db.query(RiscoMercadoLancamento).filter_by(competencia_id=comp.id).all()
    if not lancs:
        return
    raiz = etree.SubElement(financeiro, f"{{{NS}}}quadroRiscoMercado")
    for l in lancs:
        node = etree.SubElement(raiz, f"{{{NS}}}lancQuadroRiscoMercado")
        etree.SubElement(node, f"{{{NS}}}nrAnoReferencia").text = str(l.nr_ano_referencia)
        etree.SubElement(node, f"{{{NS}}}tpTrimestreReferencia").text = str(l.tp_trimestre_referencia)
        etree.SubElement(node, f"{{{NS}}}cdContaContabil").text = l.cd_conta_contabil
        etree.SubElement(node, f"{{{NS}}vlValor").text = _to_str(l.vl_valor)
        etree.SubElement(node, f"{{{NS}}}tpSinal").text = l.tp_sinal
        etree.SubElement(node, f"{{{NS}}}vlPrazoPonderadoFluxo").text = str(l.vl_prazo_ponderado_fluxo)
        etree.SubElement(node, f"{{{NS}}}tpIndexador").text = l.tp_indexador


def validar(xml_bytes: bytes) -> None:
    """Valida o XML contra o XSD oficial. Lança exceção em caso de erro."""
    settings = get_settings()
    xsd_path = settings.xsd_dir / "extraido-padrao" / settings.xsd_diops
    schema = xmlschema.XMLSchema(str(xsd_path))
    schema.validate(xml_bytes)


def gerar_e_validar(comp: Competencia, db: Session) -> Path:
    operadora = db.get(Operadora, comp.operadora_id)
    if not operadora:
        raise ValueError(f"Operadora {comp.operadora_id} não encontrada")

    xml_bytes = gerar(operadora, comp, db)
    validar(xml_bytes)

    settings = get_settings()
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    filename = f"diops_{operadora.registro_ans}_{comp.ano}T{comp.trimestre}_{timestamp}.xml"
    out_path = settings.transmissao_dir / filename
    out_path.write_bytes(xml_bytes)

    comp.xml_path = str(out_path)
    db.commit()
    return out_path
