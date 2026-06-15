"""Inicia o sistema localmente com SQLite (sem precisar Docker/Postgres).

Uso:
    python dev_server.py

- Cria/recria SQLite em data/sipsim.db
- Aplica schema via SQLAlchemy create_all
- Faz seed: 4.122 contas + 3 operadoras
- Sobe uvicorn em http://localhost:8000
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "sipsim.db"
DB_PATH.parent.mkdir(exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH.as_posix()}"

(ROOT / "data" / "transmissao").mkdir(parents=True, exist_ok=True)
(ROOT / "data" / "xsd" / "extraido-padrao").mkdir(parents=True, exist_ok=True)

PROJ_ROOT = ROOT.parent.parent
PLANO_CSV = PROJ_ROOT / "fase0-reconhecimento" / "schema-fdb" / "plano_de_contas_ans_2026_utf8.csv"
XSD_SRC = PROJ_ROOT / "fase0-reconhecimento" / "xsd-ans" / "extraido-padrao"

sys.path.insert(0, str(ROOT))


def seed_se_necessario() -> None:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.db import Base
    from app.models import ContaAns, Operadora
    print(f"[boot] Banco SQLite: {DBIPATH}")
    engine = create_engine(os.environ["DATABASE_URL"])
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    if db.query(ContaAns).count() == 0:
        print("[boot] Seedando Plano de Contas ...")
        with open(PLANO_CSV, encoding="utf-8") as f:
            rows = sorted(list(csv.DictReader(f, delimiter=";")), key=lambda r: r["codigo"])
        codigos_existentes: set[str] = set()
        for row in rows:
            cod = row["codigo"]
            parent = None
            for length in range(len(cod) - 1, 0, -1):
                cand = cod[:length]
                if cand in codigos_existentes:
                    parent = cand
                    break
            db.add(ContaAns(codigo=cod, descricao=row["descricao"], nivel=int(row["nivel"]), grupo=cod[0], parent_codigo=parent, is_sintetica=row["is_sintetica"] == "1"))
            codigos_existentes.add(cod)
        db.commit()
    if db.query(Operadora).count() == 0:
        for reg, cnpj, razao, modal in [
            ("421723", "27047334000177", "HEALTH-MED SISTEMA DE SAUDE LTDA", "Medicina de Grupo"),
            ("342955", "29780384000194", "CLIMESA CLINICA MEDICA SANT_ANA LTDA", "Medicina de Grupo"),
            ("423262", "45568546000181", "ALMA ODONTO OPERADORA DE PLANOS ODONTOLOGICOS LTDA", "Odontologia de Grupo"),
        ]:
            db.add(Operadora(registro_ans=reg, cnpj=cnpj, razao_social=razao, modalidade=modal, tipo_xsd="padrao"))
        db.commit()
    db.close()


def copiar_xsds() -> None:
    import shutil
    destino = ROOT / "data" / "xsd" / "extraido-padrao"
    for xsd_file in XSD_SRC.glob("*.xsd"):
        dst = destino / xsd_file.name
        if not dst.exists():
            shutil.copy(xsd_file, dst)


def main():
    copiar_xsds()
    seed_se_necessario()
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, log_level="info", reload=False)


if __name__ == "__main__":
    main()
