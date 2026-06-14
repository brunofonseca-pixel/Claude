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
    RiscoMercadoLancamento,
    TesteAdequacaoPassivo,
)
