"""Catálogos fiscales de la base de datos: cuentas del PGC y categorías de gasto.

Su clave primaria es el propio código (``629``, ``restauracion``), así la API puede
seguir recibiendo y devolviendo esos textos y la base de datos garantiza que existen.
"""
from sqlalchemy.orm import Session

from app.models.entities import CategoriaGasto, CuentaPgc

SIN_CUENTA = "—"  # Gastos que no se contabilizan (consumo personal)

# codigo: (descripción, tipo de cuenta, cuenta de IVA asociada)
CUENTAS_PGC = {
    "602": ("Compras de otros aprovisionamientos", "gasto", "472"),
    "621": ("Arrendamientos y cánones", "gasto", "472"),
    "622": ("Reparaciones y conservación", "gasto", "472"),
    "623": ("Servicios de profesionales independientes", "gasto", "472"),
    "624": ("Transportes", "gasto", "472"),
    "625": ("Primas de seguros", "gasto", None),
    "627": ("Publicidad, propaganda y relaciones públicas", "gasto", "472"),
    "628": ("Suministros", "gasto", "472"),
    "629": ("Otros servicios", "gasto", "472"),
    "678": ("Gastos excepcionales", "gasto", None),
    SIN_CUENTA: ("Sin cuenta contable (no deducible)", "no_contabilizable", None),
}

# nombre: (descripción, cuenta, justificar en festivo, manutención, no afecto, % IRPF, % IVA)
CATEGORIAS_GASTO = {
    "restauracion": ("Restauración y dietas", "629", True, True, False, 100, 100),
    "combustible": ("Combustible", "628", True, False, False, 100, 50),
    "alojamiento": ("Alojamiento", "629", True, False, False, 100, 100),
    "transporte": ("Transporte", "624", True, False, False, 100, 100),
    "material_oficina": ("Material de oficina", "602", True, False, False, 100, 100),
    "suministros": ("Suministros (luz, agua, internet)", "628", True, False, False, 100, 100),
    "servicios_profesionales": ("Servicios profesionales", "623", True, False, False, 100, 100),
    "publicidad": ("Publicidad", "627", True, False, False, 100, 100),
    "otros": ("Otros gastos", "629", True, False, False, 100, 100),
    "multas": ("Multas y sanciones", "678", False, False, True, 0, 0),
    "consumo_personal": ("Consumo personal", SIN_CUENTA, False, False, True, 0, 0),
}


def cargar_catalogos(db: Session) -> None:
    """Inserta las filas de catálogo que falten. Se puede llamar las veces que se quiera."""
    for codigo, (descripcion, tipo, cuenta_iva) in CUENTAS_PGC.items():
        if not db.get(CuentaPgc, codigo):
            db.add(CuentaPgc(
                id=codigo,
                codigo=codigo,
                descripcion=descripcion,
                tipo_cuenta=tipo,
                cuenta_asociada_iva=cuenta_iva,
            ))
    db.flush()

    for nombre, (descripcion, cuenta, finde, manutencion, no_afecto, irpf, iva) in CATEGORIAS_GASTO.items():
        if not db.get(CategoriaGasto, nombre):
            db.add(CategoriaGasto(
                id=nombre,
                nombre=nombre,
                descripcion=descripcion,
                cuenta_pgc_defecto_id=cuenta,
                requiere_justificacion_finde=finde,
                es_manutencion=manutencion,
                no_afecto=no_afecto,
                deducible_irpf_pct=irpf,
                deducible_iva_pct=iva,
            ))
    db.commit()
