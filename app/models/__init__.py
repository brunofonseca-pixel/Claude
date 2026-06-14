"""Exporta todos os modelos SQLAlchemy."""
from app.models.operadora import Operadora
from app.models.conta import ContaAns, ContaOperadora
from app.models.competencia import Competencia
from app.models.balancete import BalanceteLancamento
from app.models.idade_saldo import (
    ATIVO_ELEMENTOS,
    IdadeSaldoAtivo,
    IdadeSaldoPassivo,
    PASSIVO_ELEMENTOS,
    VENCIMENTOS,
    VENCIMENTOS_ATIVO,
    VENCIMENTOS_PASSIVO,
    VENCIMENTO_LABEL,
)
from app.models.lucros_prejuizos import LUCROS_PREJUIZOS_CONTAS, LucrosPrejuizosMovimentacao
from app.models.quadros_opcionais import (
    AtivoImobiliarioLancamento,
    CRC_P1_MOVIMENTACOES,
    CRC_P2_MOVIMENTACOES,
    CreditosDebitosCrcLancamento,
    FLUXO_CAIXA_CONTAS,
    FUNDOS_COMUNS_TIPOS,
    FluxoCaixaLancamento,
    FundoComumLancamento,
    FundosInvestimentosCrcLancamento,
    ModeloPadraoCapital,
    RISCO_TP_INDEXADOR,
    RISCO_TP_SINAL,
    RiscoMercadoLancamento,
    TAP_AGREGACOES,
    TesteAdequacaoPassivo,
)
from app.models.quadros_core import (
    AGRUPAMENTO_MOVIMENTACOES,
    AGRUPAMENTO_PLANOS,
    AgrupamentoContratosLancamento,
    COBERTURA_ORIGENS,
    COBERTURA_PLANOS,
    COBERTURA_PROCEDIMENTOS,
    CONTRAPRESTACOES_COBERTURAS,
    CONTRAPRESTACOES_LABELS,
    CONTRAPRESTACOES_PLANOS,
    CORRESP_LABELS,
    CORRESP_MOVIMENTACOES,
    CoberturaAssistencialLancamento,
    ContraprestacoesPecuniariasLancamento,
    CorresponsabilidadeCedidaLancamento,
    EVENTOS_LABELS,
    EVENTOS_MOVIMENTACOES,
    EVENTOS_SECOES,
    EventosIndenizaveisLancamento,
    SPESL_ATENDIMENTOS,
    SPESL_AVISOS,
    SPESL_CONTRATOS,
    SpeslLancamento,
)

__all__ = [
    # core
    "Operadora", "ContaAns", "ContaOperadora", "Competencia", "BalanceteLancamento",
    # 3.1
    "IdadeSaldoAtivo", "IdadeSaldoPassivo", "LucrosPrejuizosMovimentacao",
    "VENCIMENTOS", "VENCIMENTO_LABEL", "PASSIVO_ELEMENTOS", "ATIVO_ELEMENTOS",
    "LUCROS_PREJUIZOS_CONTAS",
    # 3.2
    "SpeslLancamento", "CoberturaAssistencialLancamento",
    "AgrupamentoContratosLancamento", "EventosIndenizaveisLancamento",
    "CorresponsabilidadeCedidaLancamento", "ContraprestacoesPecuniariasLancamento",
    "SPESL_CONTRATOS", "SPESL_AVISOS", "SPESL_ATENDIMENTOS",
    "COBERTURA_PLANOS", "COBERTURA_PROCEDIMENTOS", "COBERTURA_ORIGENS",
    "AGRUPAMENTO_PLANOS", "AGRUPAMENTO_MOVIMENTACOES",
    "EVENTOS_MOVIMENTACOES", "CORRESP_MOVIMENTACOES",
    "EVENTOS_SECOES", "EVENTOS_LABELS", "CORRESP_LABELS",
    "CONTRAPRESTACOES_PLANOS", "CONTRAPRESTACOES_COBERTURAS", "CONTRAPRESTACOES_LABELS",
    # 3.3 (opcionais)
    "AtivoImobiliarioLancamento", "FluxoCaixaLancamento", "FundoComumLancamento",
    "TesteAdequacaoPassivo", "ModeloPadraoCapital",
    "CreditosDebitosCrcLancamento", "FundosInvestimentosCrcLancamento",
    "RiscoMercadoLancamento",
    "FLUXO_CAIXA_CONTAS", "TAP_AGREGACOES", "FUNDOS_COMUNS_TIPOS",
    "CRC_P1_MOVIMENTACOES", "CRC_P2_MOVIMENTACOES",
    "RISCO_TP_SINAL", "RISCO_TP_INDEXADOR",
    "VENCIMENTOS_PASSIVO", "VENCIMENTOS_ATIVO",
]
