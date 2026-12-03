from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.exportar_sql import esquema
from app.db.seed import poblar_datos_prueba
from app.models import CategoriaGasto, Gasto, RevisionGestor
from app.services.exportacion_engine import calcular_deducibilidad

TABLAS_DEL_DIAGRAMA = {
    "asesorias", "usuarios", "clientes_autonomos", "cuentas_pgc", "categorias_gasto",
    "gastos", "justificaciones_fiscales", "revisiones_gestor", "exportaciones_contables",
    "telefonos_asesoria", "empleados_cliente", "lineas_gasto",
}


@pytest.fixture
def db():
    """SQLite en memoria con las claves ajenas activadas, como en PostgreSQL."""
    engine = create_engine("sqlite:///:memory:")
    event.listen(engine, "connect", lambda con, _: con.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(bind=engine)
    with sessionmaker(bind=engine)() as sesion:
        poblar_datos_prueba(sesion)
        yield sesion


def test_tablas_iguales_a_las_del_diagrama_relacional():
    assert set(Base.metadata.tables) == TABLAS_DEL_DIAGRAMA


def test_datos_de_prueba_cumplen_las_claves_ajenas(db):
    assert db.query(Gasto).count() == 4
    assert db.query(RevisionGestor).count() == 1
    assert db.get(Gasto, "gst-carlos-02").estado == "AMARILLO_JUSTIFICADO"


def test_se_rechaza_una_categoria_inexistente(db):
    db.get(Gasto, "gst-carlos-01").categoria = "inventada"
    with pytest.raises(IntegrityError):
        db.commit()


def test_el_script_sql_esta_al_dia():
    ruta = Path(__file__).resolve().parents[2] / "database" / "esquema.sql"
    assert ruta.read_text(encoding="utf-8").replace("\r\n", "\n") == esquema()


def test_combustible_deduce_el_irpf_entero_y_la_mitad_del_iva(db):
    """Mismos porcentajes que la app (factura-metrica/src/constants/fiscal.ts)."""
    gasto = db.get(Gasto, "gst-carlos-03")
    assert calcular_deducibilidad(gasto) == (60.0, 6.3)
    categoria = db.get(CategoriaGasto, "combustible")
    assert (categoria.deducible_irpf_pct, categoria.deducible_iva_pct) == (100, 50)
