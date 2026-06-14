"""Router de Operadoras."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.operadora import Operadora

router = APIRouter()


class OperadoraIn(BaseModel):
    registro_ans: str
    razao_social: str
    cnpj: str | None = None


class OperadoraOut(OperadoraIn):
    id: int

    model_config = {"from_attributes": True}


@router.get("/", response_model=list[OperadoraOut])
def listar(db: Session = Depends(get_db)):
    return db.query(Operadora).order_by(Operadora.registro_ans).all()


@router.post("/", response_model=OperadoraOut, status_code=201)
def criar(data: OperadoraIn, db: Session = Depends(get_db)):
    op = Operadora(**data.model_dump())
    db.add(op)
    db.commit()
    db.refresh(op)
    return op


@router.get("/{registro_ans}", response_model=OperadoraOut)
def obter(registro_ans: str, db: Session = Depends(get_db)):
    op = db.query(Operadora).filter(Operadora.registro_ans == registro_ans).first()
    if not op:
        raise HTTPException(404, "Operadora não encontrada")
    return op


@router.put("/{registro_ans}", response_model=OperadoraOut)
def atualizar(registro_ans: str, data: OperadoraIn, db: Session = Depends(get_db)):
    op = db.query(Operadora).filter(Operadora.registro_ans == registro_ans).first()
    if not op:
        raise HTTPException(404, "Operadora não encontrada")
    for k, v in data.model_dump().items():
        setattr(op, k, v)
    db.commit()
    db.refresh(op)
    return op


@router.delete("/{registro_ans}", status_code=204)
def deletar(registro_ans: str, db: Session = Depends(get_db)):
    op = db.query(Operadora).filter(Operadora.registro_ans == registro_ans).first()
    if not op:
        raise HTTPException(404, "Operadora não encontrada")
    db.delete(op)
    db.commit()
