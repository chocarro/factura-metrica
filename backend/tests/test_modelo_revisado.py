from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import pytest

from app.core.security import crear_access_token
from app.db.base import Base
from app.db.exportar_sql import esquema
from app.db.seed import poblar_datos_prueba
from app.db.session import get_db
from app.main import app
from app.models import Asesoria, EmpleadoCliente, ExportacionContable, Gasto, LineaGasto, Usuario


@pytest.fixture
def sesiones():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", lambda con, _: con.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(bind=engine)
    fabrica = sessionmaker(bind=engine)
    with fabrica() as db:
        poblar_datos_prueba(db)

    def override():
        with fabrica() as db:
            yield db

    app.dependency_overrides[get_db] = override
    yield fabrica
    app.dependency_overrides.clear()


def como_gestor():
    return TestClient(app, headers={"Authorization": f"Bearer {crear_access_token({'sub': 'usr-gestora-laura'})}"})


def claves(tabla):
    return [c.name for c in Base.metadata.tables[tabla].primary_key.columns]


def test_las_claves_naturales_son_la_clave_primaria():
    assert claves("asesorias") == ["cif"]
    assert claves("cuentas_pgc") == ["codigo"]
    assert claves("categorias_gasto") == ["nombre"]


def test_una_asesoria_puede_tener_varios_telefonos(sesiones):
    with sesiones() as db:
        asesoria = db.get(Asesoria, "B06123456")
        asesoria.anadir_telefono("600000001", "urgencias")
        db.commit()
        assert [t.numero for t in db.get(Asesoria, "B06123456").telefonos] == ["600000001", "924300100"]


def test_un_autonomo_puede_tener_empleados(sesiones):
    with sesiones() as db:
        db.add(Usuario(id="usr-empleado", asesoria_id="B06123456", email="empleado@facturametrica.test",
                       password_hash="x", rol="AUTONOMO", nombre="Eva"))
        db.add(EmpleadoCliente(usuario_id="usr-empleado", cliente_id="cli-carlos-01", puesto="Oficial"))
        db.commit()
        assert db.get(EmpleadoCliente, "usr-empleado").cliente.nombre_fiscal == "Carlos Martínez Fontanería"


def gasto_con_lineas(base):
    return {
        "clienteId": "cli-carlos-01", "asesoriaId": "B06123456", "fechaEmision": "2026-10-14T10:00:00",
        "nifEmisor": "B06123456", "razonSocialEmisor": "Papelería", "baseImponible": base, "tipoIva": 21,
        "categoria": "material_oficina",
        "lineas": [
            {"descripcion": "Bolígrafo", "cantidad": 2, "precioUnitario": 1.5, "tipoIva": 21},
            {"descripcion": "Goma", "cantidad": 1, "precioUnitario": 1, "tipoIva": 21},
        ],
    }


def test_una_factura_guarda_sus_lineas(sesiones):
    respuesta = como_gestor().post("/api/v1/gastos", json=gasto_con_lineas(4))
    assert respuesta.status_code == 201, respuesta.text
    assert [(l["numero"], l["descripcion"], l["importe"]) for l in respuesta.json()["lineas"]] == [
        (1, "Bolígrafo", 3.0), (2, "Goma", 1.0)]
    assert respuesta.json()["cuotaIva"] == 0.84
    with sesiones() as db:
        assert db.query(LineaGasto).count() == 2


def test_las_lineas_deben_sumar_la_base_imponible(sesiones):
    assert como_gestor().post("/api/v1/gastos", json=gasto_con_lineas(50)).status_code == 400


def test_la_exportacion_calcula_trimestre_y_anio(sesiones):
    columnas = Base.metadata.tables["exportaciones_contables"].columns.keys()
    assert "trimestre" not in columnas and "anio" not in columnas
    with sesiones() as db:
        lote = ExportacionContable(asesoria_id="B06123456", inicio_periodo=date(2026, 10, 1))
        db.add(lote)
        db.commit()
        assert (lote.trimestre, lote.anio) == (4, 2026)
        assert lote.fecha_exportacion is not None


def test_el_email_es_unico_en_la_propia_tabla_y_el_script_trae_la_vista():
    assert "UNIQUE (email)" in esquema()
    assert "CREATE VIEW v_exportaciones" in esquema()
    assert Base.metadata.tables["gastos"].c.nif_emisor.type.length == 20
