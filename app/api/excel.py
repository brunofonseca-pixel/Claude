"""Router de importação/exportação Excel."""
import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.competencia import Competencia

router = APIRouter()


@router.post("/{competencia_id}/importar-excel")
async def importar_excel(
    competencia_id: int,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")

    try:
        import pandas as pd  # type: ignore
        conteudo = await arquivo.read()
        df = pd.read_excel(io.BytesIO(conteudo), sheet_name=None)
        planilhas = list(df.keys())
        return {"importado": True, "planilhas": planilhas}
    except Exception as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/{competencia_id}/exportar-excel")
def exportar_excel(competencia_id: int, db: Session = Depends(get_db)):
    comp = db.get(Competencia, competencia_id)
    if not comp:
        raise HTTPException(404, "Competência não encontrada")

    try:
        import pandas as pd  # type: ignore
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            pd.DataFrame({"competencia_id": [competencia_id]}).to_excel(
                writer, sheet_name="Info", index=False
            )
        buf.seek(0)
        nome = f"sipsim_comp_{competencia_id}.xlsx"
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{nome}"'},
        )
    except Exception as exc:
        raise HTTPException(500, str(exc)) from exc
