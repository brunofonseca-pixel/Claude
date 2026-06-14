"""Serviço de geração de XML DIOPS."""
from pathlib import Path
from xml.etree import ElementTree as ET

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.balancete import BalanceteLancamento
from app.models.competencia import Competencia
from app.models.operadora import Operadora


def gerar_xml_diops(db: Session, competencia_id: int) -> Path:
    """Gera o arquivo XML DIOPS e retorna o caminho do arquivo."""
    settings = get_settings()
    comp = db.get(Competencia, competencia_id)
    if comp is None:
        raise ValueError(f"Competência {competencia_id} não encontrada")

    operadora = db.get(Operadora, comp.operadora_id)
    if operadora is None:
        raise ValueError(f"Operadora {comp.operadora_id} não encontrada")

    root = ET.Element("DIOPS")

    # Cabeçalho
    cabecalho = ET.SubElement(root, "Cabecalho")
    ET.SubElement(cabecalho, "RegistroAns").text = operadora.registro_ans
    ET.SubElement(cabecalho, "RazaoSocial").text = operadora.razao_social
    ET.SubElement(cabecalho, "CNPJ").text = operadora.cnpj or ""
    ET.SubElement(cabecalho, "Ano").text = str(comp.ano)
    ET.SubElement(cabecalho, "Mes").text = f"{comp.mes:02d}"

    # Balancete
    lancamentos = (
        db.query(BalanceteLancamento)
        .filter(BalanceteLancamento.competencia_id == competencia_id)
        .all()
    )
    if lancamentos:
        balancete_el = ET.SubElement(root, "Balancete")
        for lanc in lancamentos:
            item = ET.SubElement(balancete_el, "Lancamento")
            ET.SubElement(item, "Conta").text = lanc.conta_ans_codigo
            ET.SubElement(item, "SaldoInicial").text = str(lanc.saldo_inicial)
            ET.SubElement(item, "Debitos").text = str(lanc.debitos)
            ET.SubElement(item, "Creditos").text = str(lanc.creditos)
            ET.SubElement(item, "SaldoFinal").text = str(lanc.saldo_final)

    # Escrever arquivo
    settings.transmissao_dir.mkdir(parents=True, exist_ok=True)
    xml_path = settings.transmissao_dir / f"{competencia_id}.xml"
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(str(xml_path), encoding="unicode", xml_declaration=True)
    return xml_path
