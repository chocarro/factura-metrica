"""Genera database/esquema.sql y database/datos_prueba.sql a partir de los modelos.

Uso, desde backend/:  python -m app.db.exportar_sql
"""
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateIndex, CreateTable

import app.models  # noqa: F401
from app.db.base import Base
from app.db.seed import poblar_datos_prueba

CARPETA = Path(__file__).resolve().parents[3] / "database"
AVISO = "-- Generado con `python -m app.db.exportar_sql`. No editar a mano.\n"
VISTA_EXPORTACIONES = """-- El trimestre y el año no se guardan: se calculan a partir del periodo exportado.
CREATE VIEW v_exportaciones AS
SELECT e.*,
       CAST(EXTRACT(QUARTER FROM e.inicio_periodo) AS INTEGER) AS trimestre,
       CAST(EXTRACT(YEAR FROM e.inicio_periodo) AS INTEGER) AS anio
FROM exportaciones_contables e;"""


def esquema() -> str:
    dialecto = postgresql.dialect()
    bloques = [AVISO + "-- Esquema de FacturaMétrica para PostgreSQL 15."]
    for tabla in Base.metadata.sorted_tables:
        bloques.append(str(CreateTable(tabla).compile(dialect=dialecto)).strip() + ";")
        for indice in sorted(tabla.indexes, key=lambda i: i.name):
            bloques.append(str(CreateIndex(indice).compile(dialect=dialecto)).strip() + ";")
    bloques.append(VISTA_EXPORTACIONES)
    texto = "\n\n".join(bloques) + "\n"
    return "\n".join(linea.rstrip().replace("\t", "    ") for linea in texto.split("\n"))


def literal(valor) -> str:
    if valor is None:
        return "NULL"
    if isinstance(valor, bool):
        return "TRUE" if valor else "FALSE"
    if isinstance(valor, (int, float)):
        return str(valor)
    if isinstance(valor, datetime):
        return f"'{valor.isoformat(sep=' ', timespec='seconds')}'"
    if isinstance(valor, date):
        return f"'{valor.isoformat()}'"
    return "'" + str(valor).replace("'", "''") + "'"


def datos_prueba() -> str:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    with sessionmaker(bind=engine)() as db:
        poblar_datos_prueba(db)
    bloques = [
        AVISO + "-- Datos de prueba (ficticios). Ejecutar después de esquema.sql.\n"
        "-- Contraseñas de acceso: ver database/README.md.",
        "BEGIN;",
    ]
    with engine.connect() as conexion:
        for tabla in Base.metadata.sorted_tables:
            columnas = ", ".join(c.name for c in tabla.columns)
            filas = conexion.execute(select(tabla).order_by(*tabla.primary_key.columns)).all()
            if not filas:
                continue
            valores = ",\n".join("    (" + ", ".join(literal(v) for v in f) + ")" for f in filas)
            bloques.append(f"INSERT INTO {tabla.name} ({columnas}) VALUES\n{valores};")
    bloques.append("COMMIT;")
    return "\n\n".join(bloques) + "\n"


if __name__ == "__main__":
    CARPETA.mkdir(exist_ok=True)
    (CARPETA / "esquema.sql").write_text(esquema(), encoding="utf-8", newline="\n")
    (CARPETA / "datos_prueba.sql").write_text(datos_prueba(), encoding="utf-8", newline="\n")
    print(f"SQL generado en {CARPETA}")
