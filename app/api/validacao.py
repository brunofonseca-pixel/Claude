"""Router de Validação XML (DIOPS)."""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models.competencia import Competencia

router = APIRouter()


@router.post("/{competencia_id}/validar")
def validar(competencia_id: int, db: Session = Depends(get_db)):
    """Valida o XML gerado contra o XSD ANS."""
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")

    settings = get_settings()
    xsd_path = settings.xsd_dir / "extraido-padrao" / settings.xsd_diops

    if not xsd_path.exists():
        raise HTTPException(422, f"XSD não encontrado: {xsd_path}")

    xml_path = settings.transmissao_dir / f"{competencia_id}.xml"
    if not xml_path.exists():
        raise HTTPException(422, "XML não gerado. Gere o XML antes de validar.")

    try:
        import xmlschema  # type: ignore
        schema = xmlschema.XMLSchema(str(xsd_path))
        errors = list(schema.iter_errors(str(xml_path)))
        if errors:
            return {"valido": False, "erros": [str(e) for e in errors]}
        comp.status = "validado"
        db.commit()
        return {"valido": True, "erros": []}
    except Exception as exc:
        raise HTTPException(500, str(exc)) from exc
