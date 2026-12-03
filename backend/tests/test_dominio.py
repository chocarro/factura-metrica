from datetime import date

import pytest

from app.models import Asesoria, ClienteAutonomo, Gasto, LineaGasto, Usuario
from app.schemas.comprobante import DatosExtraidosResponse
from app.services.exportacion_engine import GeneradorCsv, GeneradorExportacion, GeneradorJson, crear_generador
from app.services.fiscal import REGLAS, ReglaFiscal


@pytest.mark.parametrize("clase", [Asesoria, Usuario, ClienteAutonomo, Gasto, LineaGasto])
def test_las_columnas_son_privadas_y_se_accede_por_propiedades(clase):
    privados = [a.key for a in clase.__mapper__.column_attrs]
    assert privados and all(nombre.startswith("_") for nombre in privados)
    assert all(hasattr(clase, nombre[1:]) for nombre in privados)


def test_el_objeto_protege_sus_datos():
    assert Usuario(email="  Ana@Test.ES ").email == "ana@test.es"
    assert Asesoria(cif=" b06123456 ").cif == "B06123456"
    with pytest.raises(ValueError):
        LineaGasto(cantidad=0)


def test_quien_puede_gestionar_a_quien():
    asesor = Usuario(id="g", asesoria_id="B1", rol="ASESOR")
    propio = Usuario(id="c", asesoria_id="B1", rol="AUTONOMO")
    ajeno = Usuario(id="x", asesoria_id="B2", rol="AUTONOMO")
    assert asesor.es_gestor and not propio.es_gestor
    assert asesor.puede_gestionar(propio)
    assert not asesor.puede_gestionar(ajeno)
    assert propio.puede_gestionar(propio) and not propio.puede_gestionar(asesor)


def test_el_gasto_cambia_de_estado_por_sus_metodos():
    gasto = Gasto(estado_semaforo="amarillo", estado="AMARILLO_PENDIENTE_JUSTIFICACION")
    gasto.justificar("Comida con un cliente")
    assert gasto.estado == "AMARILLO_JUSTIFICADO"
    gasto.revisar("aprobado", gestor_id="g")
    assert (gasto.estado, gasto.estado_semaforo) == ("APROBADO_GESTOR", "verde")
    gasto.revisar("rechazado", comentario="No procede", gestor_id="g")
    assert (gasto.estado, gasto.motivo_riesgo) == ("ROJO_NO_DEDUCIBLE", "No procede")
    assert [r.decision for r in gasto.revisiones] == ["APROBADO", "RECHAZADO"]


def test_cada_regla_fiscal_es_una_estrategia():
    assert len(REGLAS) == 5 and all(isinstance(r, ReglaFiscal) for r in REGLAS)
    datos = DatosExtraidosResponse(
        fechaEmision=f"{date(2026, 10, 17)}T12:00:00", nifEmisor="B06123456", razonSocialEmisor="Bar",
        nifReceptor=None, baseImponible=10, tipoIva=10, cuotaIva=1, total=11,
        categoria="material_oficina", tipoDocumento="ticket")
    resultados = [r.evaluar(datos) for r in REGLAS]
    assert [r.semaforo for r in resultados if r] == ["amarillo"]


@pytest.mark.parametrize("formato,clase", [("CSV", GeneradorCsv), ("JSON", GeneradorJson), ("A3", GeneradorCsv)])
def test_la_fabrica_devuelve_el_generador_del_formato(formato, clase):
    generador = crear_generador(formato)
    assert isinstance(generador, clase) and isinstance(generador, GeneradorExportacion)
