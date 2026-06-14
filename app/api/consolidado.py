"""Router de consolidado/XML de transmissão."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models.competencia import Competencia

router = APIRouter()


@router.post("/{competencia_id}/gerar-xml")
def gerar_xml(competencia_id: int, db: Session = Depends(get_db)):
    """Gera o arquivo XML DIOPS para transmissão."""
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")

    settings = get_settings()
    settings.transmissao_dir.mkdir(parents=True, exist_ok=True)
    xml_path = settings.transmissao_dir / f"{competencia_id}.xml"

    # Estrutura mínima — a ser expandida pelo serviço de geração
    xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<DIOPS>
  <competencia>
    <ano>{comp.ano}</ano>
    <mes>{comp.mes:02d}</mes>
    <operadora_id>{comp.operadora_id}</operadora_id>
  </competencia>
</DIOPS>
"""
    xml_path.write_text(xml_content, encoding="utf-8")
    return {"gerado": True, "arquivo": str(xml_path)}


@router.get("/{competencia_id}/download-xml")
def download_xml(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")

    settings = get_settings()
    xml_path = settings.transmissao_dir / f"{competencia_id}.xml"
    if not xml_path.exists():
        raise HTTPException(404, "XML não gerado")

    return FileResponse(
        str(xml_path),
        media_type="application/xml",
        filename=f"diops_{comp.operadora_id}_{comp.ano}{comp.mes:02d}.xml",
    )
