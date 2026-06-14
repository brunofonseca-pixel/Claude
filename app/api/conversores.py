"""Router de conversores utilitários."""
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/conversores")


@router.post("/xlsx-para-json")
async def xlsx_para_json(arquivo: UploadFile = File(...)):
    """Converte um arquivo Excel para JSON."""
    try:
        import io
        import pandas as pd  # type: ignore
        conteudo = await arquivo.read()
        dfs = pd.read_excel(io.BytesIO(conteudo), sheet_name=None)
        resultado = {sheet: df.to_dict(orient="records") for sheet, df in dfs.items()}
        return JSONResponse(content=resultado)
    except Exception as exc:
        raise HTTPException(422, str(exc)) from exc
