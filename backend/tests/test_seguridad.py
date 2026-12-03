import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import crear_access_token
from app.db.base import Base
from app.db.seed import poblar_datos_prueba
from app.db.session import get_db
from app.main import app
from app.models import Asesoria, Usuario

PROPIA = "B06123456"
AJENA = "B06654321"


@pytest.fixture
def sesiones():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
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


def cliente_de(fabrica, **filtro):
    with fabrica() as db:
        usuario = db.query(Usuario).filter_by(**filtro).first()
        token = crear_access_token({"sub": usuario.id})
    return TestClient(app, headers={"Authorization": f"Bearer {token}"})


def gestor(fabrica, asesoria=PROPIA):
    with fabrica() as db:
        ids = [u.id for u in db.query(Usuario).filter_by(asesoria_id=asesoria) if u.es_gestor]
    return cliente_de(fabrica, id=ids[0])


def autonomo(fabrica):
    with fabrica() as db:
        carlos = db.get(Asesoria, PROPIA)
        usuario_id = next(u.id for u in carlos.usuarios if u.perfil_autonomo and u.perfil_autonomo.id == "cli-carlos-01")
    return cliente_de(fabrica, id=usuario_id)


@pytest.mark.parametrize("metodo,ruta", [
    ("get", "/api/v1/gastos"), ("post", "/api/v1/gastos"), ("get", "/api/v1/gastos/x"),
    ("put", "/api/v1/gastos/x"), ("delete", "/api/v1/gastos/x"), ("post", "/api/v1/gastos/x/justificar"),
    ("post", "/api/v1/gastos/x/revisar"), ("get", "/api/v1/clientes"), ("post", "/api/v1/clientes"),
    ("get", "/api/v1/clientes/x"), ("put", "/api/v1/clientes/x"), ("delete", "/api/v1/clientes/x"),
    ("get", "/api/v1/clientes/x/empleados"), ("post", "/api/v1/clientes/x/empleados"),
    ("get", "/api/v1/asesorias"), ("get", f"/api/v1/asesorias/{PROPIA}/telefonos"),
    ("get", "/api/v1/exportaciones"), ("post", "/api/v1/exportaciones"), ("get", "/api/v1/exportaciones/x"),
    ("get", "/api/v1/exportaciones/x/descargar"), ("post", "/api/v1/demo/poblar"),
])
def test_sin_token_no_se_entra(sesiones, metodo, ruta):
    assert getattr(TestClient(app), metodo)(ruta).status_code == 401


def test_una_asesoria_no_ve_los_datos_de_otra(sesiones):
    otra = gestor(sesiones, AJENA)
    assert otra.get("/api/v1/clientes/cli-carlos-01").status_code == 404
    assert all(g["asesoriaId"] == AJENA for g in otra.get("/api/v1/gastos").json())
    assert [a["cif"] for a in otra.get("/api/v1/asesorias").json()] == [AJENA]
    assert otra.get(f"/api/v1/asesorias/{PROPIA}/telefonos").status_code == 404


def test_un_autonomo_solo_ve_lo_suyo_y_no_revisa_ni_exporta(sesiones):
    carlos = autonomo(sesiones)
    gastos = carlos.get("/api/v1/gastos").json()
    assert gastos and {g["clienteId"] for g in gastos} == {"cli-carlos-01"}
    assert carlos.post(f"/api/v1/gastos/{gastos[0]['id']}/revisar", json={"decision": "aprobado"}).status_code == 403
    assert carlos.get("/api/v1/exportaciones").status_code == 403


def test_gestion_de_telefonos(sesiones):
    asesor = gestor(sesiones)
    ruta = f"/api/v1/asesorias/{PROPIA}/telefonos"
    assert asesor.post(ruta, json={"numero": "600000001", "descripcion": "urgencias"}).status_code == 201
    assert asesor.post(ruta, json={"numero": "600000001"}).status_code == 400
    assert "600000001" in [t["numero"] for t in asesor.get(ruta).json()]
    assert asesor.delete(f"{ruta}/600000001").status_code == 204
    assert "600000001" not in [t["numero"] for t in asesor.get(ruta).json()]


def test_un_autonomo_da_de_alta_a_un_empleado_que_sube_gastos_a_su_nombre(sesiones):
    carlos = autonomo(sesiones)
    ruta = "/api/v1/clientes/cli-carlos-01/empleados"
    alta = carlos.post(ruta, json={"nombre": "Eva", "email": "Eva@facturametrica.test",
                                   "password": "Segura2026", "puesto": "Oficial"})
    assert alta.status_code == 201, alta.text
    assert carlos.post(ruta, json={"nombre": "Eva", "email": "eva@facturametrica.test",
                                   "password": "Segura2026"}).status_code == 400
    eva = cliente_de(sesiones, email="eva@facturametrica.test")
    assert {g["clienteId"] for g in eva.get("/api/v1/gastos").json()} == {"cli-carlos-01"}
    assert eva.get(ruta).status_code == 403
    assert carlos.delete(f"{ruta}/{alta.json()['usuarioId']}").status_code == 204
    assert carlos.get(ruta).json() == []


def test_solo_se_exportan_gastos_verdes_o_aprobados(sesiones):
    asesor = gestor(sesiones)
    gastos = asesor.get("/api/v1/gastos").json()
    assert any(g["estadoSemaforo"] == "amarillo" for g in gastos)
    anio = int(gastos[0]["fechaEmision"][:4])
    verdes = sum(1 for g in gastos if g["estadoSemaforo"] == "verde"
                 and g["fechaEmision"].startswith(str(anio)) and int(g["fechaEmision"][5:7]) in (10, 11, 12))
    lote = asesor.post("/api/v1/exportaciones", json={"asesoriaId": PROPIA, "trimestre": 4, "anio": anio, "formato": "CSV"})
    assert lote.status_code == 201, lote.text
    assert lote.json()["numAsientos"] == verdes


def test_la_demo_se_puede_cargar_sin_token_solo_con_la_base_vacia():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    fabrica = sessionmaker(bind=engine)

    def override():
        with fabrica() as db:
            yield db

    app.dependency_overrides[get_db] = override
    anonimo = TestClient(app)
    assert anonimo.post("/api/v1/demo/poblar").status_code == 200
    assert anonimo.post("/api/v1/demo/poblar").status_code == 401
    app.dependency_overrides.clear()
