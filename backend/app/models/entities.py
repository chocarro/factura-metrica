"""Modelo relacional de FacturaMétrica (ver database/README.md y el diagrama relacional)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import relationship, synonym

from app.db.base import Base

ROLES = ("ADMIN", "ASESOR", "AUTONOMO")
PLANES = ("basico", "profesional")
SEMAFOROS = ("verde", "amarillo", "rojo")
TIPOS_DOCUMENTO = ("ticket", "factura_pdf", "factura_imagen")
ESTADOS_GASTO = (
    "VERDE_DEDUCIBLE",
    "AMARILLO_PENDIENTE_JUSTIFICACION",
    "AMARILLO_JUSTIFICADO",
    "ROJO_NO_DEDUCIBLE",
    "APROBADO_GESTOR",
    "EXPORTADO_CONTABILIZADO",
)
DECISIONES = ("APROBADO", "RECHAZADO")
FORMATOS_EXPORTACION = ("CSV", "JSON", "A3", "SAGE")

ESTADO_POR_SEMAFORO = {
    "verde": "VERDE_DEDUCIBLE",
    "amarillo": "AMARILLO_PENDIENTE_JUSTIFICACION",
    "rojo": "ROJO_NO_DEDUCIBLE",
}


def generar_uuid():
    return str(uuid.uuid4())


def ahora():
    return datetime.now(timezone.utc)


def en_lista(columna: str, valores: tuple, nombre: str) -> CheckConstraint:
    """Restricción CHECK portable (PostgreSQL y SQLite) en lugar de un tipo ENUM."""
    lista = ", ".join(f"'{v}'" for v in valores)
    return CheckConstraint(f"{columna} IN ({lista})", name=nombre)


def importe(precision: int = 12):
    return Numeric(precision, 2, asdecimal=False)


def estado_inicial(context) -> str:
    semaforo = context.get_current_parameters().get("estado_semaforo") or "verde"
    return ESTADO_POR_SEMAFORO[semaforo]


class Asesoria(Base):
    __tablename__ = "asesorias"
    __table_args__ = (en_lista("plan_suscripcion", PLANES, "ck_asesorias_plan"),)

    cif = Column(String(9), primary_key=True)
    id = synonym("cif")
    razon_social = Column(String(150), nullable=False)
    email_contacto = Column(String(120), nullable=False)
    codigo_invitacion = Column(String(12), unique=True, nullable=False)
    plan_suscripcion = Column(String(20), nullable=False, default="basico")
    activo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=ahora)

    usuarios = relationship("Usuario", back_populates="asesoria", cascade="all, delete-orphan")
    gastos = relationship("Gasto", back_populates="asesoria")
    exportaciones = relationship("ExportacionContable", back_populates="asesoria")
    telefonos = relationship("TelefonoAsesoria", cascade="all, delete-orphan", order_by="TelefonoAsesoria.numero")

    def anadir_telefono(self, numero: str, descripcion: str | None = None) -> None:
        self.telefonos.append(TelefonoAsesoria(numero=numero, descripcion=descripcion))

    @property
    def telefono(self) -> str | None:
        return self.telefonos[0].numero if self.telefonos else None

    @telefono.setter
    def telefono(self, numero: str | None) -> None:
        self.telefonos = [TelefonoAsesoria(numero=numero)] if numero else []


class TelefonoAsesoria(Base):
    __tablename__ = "telefonos_asesoria"

    asesoria_cif = Column(String(9), ForeignKey("asesorias.cif", ondelete="CASCADE"), primary_key=True)
    numero = Column(String(20), primary_key=True)
    descripcion = Column(String(40), nullable=True)


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (en_lista("rol", ROLES, "ck_usuarios_rol"),)

    id = Column(String(36), primary_key=True, default=generar_uuid)
    asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(60), nullable=False)  # bcrypt
    rol = Column(String(20), nullable=False, default="AUTONOMO")
    nombre = Column(String(80), nullable=False)
    apellidos = Column(String(120), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=ahora)

    asesoria = relationship("Asesoria", back_populates="usuarios")
    perfil_autonomo = relationship(
        "ClienteAutonomo",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="ClienteAutonomo.usuario_id",
    )


class ClienteAutonomo(Base):
    __tablename__ = "clientes_autonomos"

    id = Column(String(36), primary_key=True, default=generar_uuid)
    usuario_id = Column(String(36), ForeignKey("usuarios.id"), unique=True, nullable=False)
    asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    gestor_id = Column(String(36), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    nif = Column(String(9), unique=True, nullable=False, index=True)
    nombre_fiscal = Column(String(150), nullable=False)
    actividad_iae = Column(String(120), nullable=True)
    telefono = Column(String(20), nullable=True)
    domicilio_fiscal = Column(String(200), nullable=True)
    recordatorios = Column(Boolean, nullable=False, default=True)
    fecha_alta = Column(DateTime(timezone=True), default=ahora)

    usuario = relationship("Usuario", back_populates="perfil_autonomo", foreign_keys=[usuario_id])
    gestor = relationship("Usuario", foreign_keys=[gestor_id])
    gastos = relationship("Gasto", back_populates="cliente", cascade="all, delete-orphan")
    empleados = relationship("EmpleadoCliente", back_populates="cliente", cascade="all, delete-orphan")


class EmpleadoCliente(Base):
    """Personas a cargo de un autónomo que también suben gastos a su nombre."""

    __tablename__ = "empleados_cliente"

    usuario_id = Column(String(36), ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    cliente_id = Column(String(36), ForeignKey("clientes_autonomos.id", ondelete="CASCADE"), nullable=False, index=True)
    puesto = Column(String(60), nullable=True)

    usuario = relationship("Usuario")
    cliente = relationship("ClienteAutonomo", back_populates="empleados")


class CuentaPgc(Base):
    __tablename__ = "cuentas_pgc"

    codigo = Column(String(10), primary_key=True)
    id = synonym("codigo")
    descripcion = Column(String(150), nullable=False)
    tipo_cuenta = Column(String(30), nullable=False, default="gasto")
    cuenta_asociada_iva = Column(String(10), nullable=True)


class CategoriaGasto(Base):
    __tablename__ = "categorias_gasto"

    nombre = Column(String(60), primary_key=True)
    id = synonym("nombre")
    cuenta_pgc_defecto_id = Column("cuenta_pgc_defecto", String(10), ForeignKey("cuentas_pgc.codigo"), nullable=False)
    descripcion = Column(Text, nullable=True)
    requiere_justificacion_finde = Column(Boolean, nullable=False, default=True)
    es_manutencion = Column(Boolean, nullable=False, default=False)
    no_afecto = Column(Boolean, nullable=False, default=False)
    deducible_irpf_pct = Column(Numeric(5, 2, asdecimal=False), nullable=False, default=100)
    deducible_iva_pct = Column(Numeric(5, 2, asdecimal=False), nullable=False, default=100)

    cuenta_pgc_defecto = relationship("CuentaPgc")


class Gasto(Base):
    __tablename__ = "gastos"
    __table_args__ = (
        en_lista("tipo_documento", TIPOS_DOCUMENTO, "ck_gastos_tipo_documento"),
        en_lista("estado_semaforo", SEMAFOROS, "ck_gastos_semaforo"),
        en_lista("estado", ESTADOS_GASTO, "ck_gastos_estado"),
    )

    id = Column(String(36), primary_key=True, default=generar_uuid)
    cliente_id = Column(String(36), ForeignKey("clientes_autonomos.id"), nullable=False, index=True)
    asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    # Los atributos conservan el nombre que usa la API; la columna es la clave ajena.
    categoria = Column("categoria", String(60), ForeignKey("categorias_gasto.nombre"), nullable=False)
    cuenta_pgc = Column(
        "cuenta_pgc", String(10), ForeignKey("cuentas_pgc.codigo"), nullable=False, default="629"
    )
    exportacion_id = Column(
        String(36), ForeignKey("exportaciones_contables.id", ondelete="SET NULL"), nullable=True, index=True
    )

    tipo_documento = Column(String(30), nullable=False, default="ticket")
    fecha_emision = Column(DateTime(timezone=True), nullable=False)  # incluye la hora
    nif_emisor = Column(String(20), nullable=True)  # NIF, NIE, CIF o NIF-IVA extranjero
    razon_social_emisor = Column(String(150), nullable=False)
    nif_receptor = Column(String(9), nullable=True)

    base_imponible = Column(importe(), nullable=False)
    tipo_iva = Column(Integer, nullable=False, default=21)
    cuota_iva = Column(importe(), nullable=False)
    total = Column(importe(), nullable=False)

    estado_semaforo = Column(String(20), nullable=False, default="verde")
    estado = Column(String(40), nullable=False, default=estado_inicial)
    motivo_riesgo = Column(Text, nullable=True)

    url_documento = Column(Text, nullable=True)
    hash_sha256 = Column(String(64), nullable=True)
    enviado_en = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=ahora)

    asesoria = relationship("Asesoria", back_populates="gastos")
    cliente = relationship("ClienteAutonomo", back_populates="gastos")
    exportacion = relationship("ExportacionContable", back_populates="gastos")
    justificacion = relationship("JustificacionFiscal", back_populates="gasto", uselist=False, cascade="all, delete-orphan")
    revisiones = relationship("RevisionGestor", back_populates="gasto", cascade="all, delete-orphan")
    lineas = relationship("LineaGasto", cascade="all, delete-orphan", order_by="LineaGasto.numero")


class LineaGasto(Base):
    """Línea de detalle de una factura. Un ticket simplificado puede no tener ninguna."""

    __tablename__ = "lineas_gasto"

    gasto_id = Column(String(36), ForeignKey("gastos.id", ondelete="CASCADE"), primary_key=True)
    numero = Column(Integer, primary_key=True)
    descripcion = Column(String(200), nullable=False)
    cantidad = Column(importe(10), nullable=False, default=1)
    precio_unitario = Column(importe(), nullable=False)
    tipo_iva = Column(Integer, nullable=False, default=21)

    @property
    def importe(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)


class JustificacionFiscal(Base):
    __tablename__ = "justificaciones_fiscales"

    id = Column(String(36), primary_key=True, default=generar_uuid)
    gasto_id = Column(String(36), ForeignKey("gastos.id"), unique=True, nullable=False)
    pregunta_asesor = Column(Text, nullable=True)
    motivo_profesional = Column(Text, nullable=False)
    nombre_cliente_reunion = Column(String(150), nullable=True)
    nif_cliente_reunion = Column(String(9), nullable=True)
    fecha_registro = Column(DateTime(timezone=True), default=ahora)

    gasto = relationship("Gasto", back_populates="justificacion")


class RevisionGestor(Base):
    __tablename__ = "revisiones_gestor"
    __table_args__ = (en_lista("decision", DECISIONES, "ck_revisiones_decision"),)

    id = Column(String(36), primary_key=True, default=generar_uuid)
    gasto_id = Column(String(36), ForeignKey("gastos.id"), nullable=False, index=True)
    # Admite NULL mientras el endpoint de revisión no exija iniciar sesión.
    gestor_id = Column(String(36), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    decision = Column(String(20), nullable=False)
    comentario = Column(Text, nullable=True)
    fecha = Column(DateTime(timezone=True), default=ahora)

    gasto = relationship("Gasto", back_populates="revisiones")
    gestor = relationship("Usuario")


class ExportacionContable(Base):
    __tablename__ = "exportaciones_contables"
    __table_args__ = (
        en_lista("formato", FORMATOS_EXPORTACION, "ck_exportaciones_formato"),
    )

    id = Column(String(36), primary_key=True, default=generar_uuid)
    asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    gestor_id = Column(String(36), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    cliente_id = Column(String(36), ForeignKey("clientes_autonomos.id", ondelete="SET NULL"), nullable=True)
    inicio_periodo = Column(Date, nullable=False)  # primer día del trimestre exportado
    formato = Column(String(20), nullable=False, default="CSV")
    num_asientos = Column(Integer, nullable=False, default=0)
    total_importe = Column(importe(14), nullable=False, default=0.0)
    url_descarga = Column(Text, nullable=True)
    fecha_exportacion = Column(DateTime(timezone=True), nullable=False, default=ahora)
    created_at = synonym("fecha_exportacion")

    asesoria = relationship("Asesoria", back_populates="exportaciones")
    gastos = relationship("Gasto", back_populates="exportacion")

    @property
    def trimestre(self) -> int:
        return (self.inicio_periodo.month - 1) // 3 + 1

    @property
    def anio(self) -> int:
        return self.inicio_periodo.year
