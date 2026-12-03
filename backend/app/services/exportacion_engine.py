import json
import re
from abc import ABC, abstractmethod
from typing import List
from app.models.entities import Gasto
from app.schemas.exportacion import AsientoExportado

CUENTAS_PGC_NOMBRES = {
    "629": "Otros servicios",
    "628": "Suministros",
    "627": "Publicidad, propaganda y relaciones públicas",
    "623": "Servicios de profesionales independientes",
    "602": "Compras de otros aprovisionamientos",
}

CATEGORIAS_NOMBRES = {
    "material_oficina": "Material de oficina",
    "combustible": "Combustible",
    "restauracion": "Restauración y dietas",
    "suministros": "Suministros (luz, agua, internet)",
    "servicios_profesionales": "Servicios profesionales",
    "multas": "Multas y sanciones",
    "otros": "Otros gastos",
}

COLUMNAS = [
    ("fecha", "Fecha"),
    ("nifCliente", "NIF cliente"),
    ("cliente", "Cliente"),
    ("nifEmisor", "NIF emisor"),
    ("emisor", "Emisor"),
    ("cuentaPgc", "Cuenta PGC"),
    ("descripcionCuenta", "Descripción cuenta"),
    ("categoria", "Categoría"),
    ("baseImponible", "Base imponible"),
    ("tipoIva", "Tipo IVA"),
    ("cuotaIva", "Cuota IVA"),
    ("ivaDeducible", "IVA deducible"),
    ("baseDeducibleIrpf", "Base deducible IRPF"),
    ("total", "Total"),
    ("justificacion", "Justificación"),
]


def convertir_gastos_a_asientos(gastos: List[Gasto]) -> List[AsientoExportado]:
    """Transforma las entidades Gasto en asientos contables normalizados."""
    asientos: List[AsientoExportado] = []
    for g in gastos:
        base_ded, iva_ded = g.deducibilidad()
        nombre_cliente = ""
        nif_cliente = ""
        if g.cliente:
            nombre_cliente = g.cliente.nombre_fiscal
            nif_cliente = g.cliente.nif

        justificacion_texto = ""
        if g.justificacion and g.justificacion.motivo_profesional:
            justificacion_texto = g.justificacion.motivo_profesional

        asiento = AsientoExportado(
            fecha=g.fecha_emision.strftime("%Y-%m-%d") if g.fecha_emision else "",
            nifCliente=nif_cliente,
            cliente=nombre_cliente,
            nifEmisor=g.nif_emisor or "",
            emisor=g.razon_social_emisor or "",
            cuentaPgc=g.cuenta_pgc or "629",
            descripcionCuenta=CUENTAS_PGC_NOMBRES.get(g.cuenta_pgc or "629", "Gastos diversos"),
            categoria=CATEGORIAS_NOMBRES.get(g.categoria, g.categoria),
            baseImponible=round(g.base_imponible, 2),
            tipoIva=g.tipo_iva,
            cuotaIva=round(g.cuota_iva, 2),
            ivaDeducible=iva_ded,
            baseDeducibleIrpf=base_ded,
            total=round(g.total, 2),
            justificacion=justificacion_texto,
        )
        asientos.append(asiento)
    return asientos


class GeneradorExportacion(ABC):
    """Patrón Strategy: un generador por formato de salida (RF-11)."""

    extension: str
    media_type: str

    @abstractmethod
    def generar(self, asientos: List[AsientoExportado], metadatos: dict) -> str:
        """Convierte los asientos en el contenido del fichero."""


class GeneradorCsv(GeneradorExportacion):
    """CSV para Excel y programas contables españoles: separador ';', coma decimal y BOM UTF-8."""

    extension = "csv"
    media_type = "text/csv; charset=utf-8"

    def generar(self, asientos, metadatos):
        cabecera = ";".join(titulo for _, titulo in COLUMNAS)
        filas = [
            ";".join(str(getattr(a, clave)) if clave == "tipoIva" else self._celda(getattr(a, clave))
                     for clave, _ in COLUMNAS)
            for a in asientos
        ]
        return "\ufeff" + "\r\n".join([cabecera] + filas)

    @staticmethod
    def _celda(valor) -> str:
        texto = f"{valor:.2f}".replace(".", ",") if isinstance(valor, float) else str(valor)
        if re.search(r'[;"\n\r]', texto):
            escapado = texto.replace('"', '""')
            return f'"{escapado}"'
        return texto


class GeneradorJson(GeneradorExportacion):
    extension = "json"
    media_type = "application/json; charset=utf-8"

    def generar(self, asientos, metadatos):
        data = {**metadatos, "asientos": [a.model_dump() for a in asientos]}
        return json.dumps(data, indent=2, ensure_ascii=False)


GENERADORES = {"CSV": GeneradorCsv, "JSON": GeneradorJson}


def crear_generador(formato: str) -> GeneradorExportacion:
    """Fábrica: los formatos sin generador propio salen en CSV."""
    return GENERADORES.get(formato.upper(), GeneradorCsv)()
