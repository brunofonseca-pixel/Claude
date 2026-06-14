"""Serviço de validação XML contra XSD ANS."""
from pathlib import Path

from app.config import get_settings


def validar_xml(xml_path: Path) -> list[str]:
    """Valida um XML contra o XSD DIOPS. Retorna lista de erros (vazia = válido)."""
    try:
        import xmlschema  # type: ignore
    except ImportError as exc:
        raise RuntimeError("xmlschema não instalado") from exc

    settings = get_settings()
    xsd_path = settings.xsd_dir / "extraido-padrao" / settings.xsd_diops

    if not xsd_path.exists():
        raise FileNotFoundError(f"XSD não encontrado: {xsd_path}")

    schema = xmlschema.XMLSchema(str(xsd_path))
    erros = [str(e) for e in schema.iter_errors(str(xml_path))]
    return erros
