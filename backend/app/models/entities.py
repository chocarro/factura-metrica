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

from app.core.security import verify_password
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

LIMITE_MANUTENCION = 26.67  # art. 30.5 LIRPF, sin pernocta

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


def acceso(privado: str, normalizar=None):
    """Expone una columna privada como propiedad, validando lo que se escribe."""

    def leer(self):
        return getattr(self, privado)

    def escribir(self, valor):
        setattr(self, privado, normalizar(valor) if normalizar and valor is not None else valor)

    return synonym(privado, descriptor=property(leer, escribir))


def mayusculas(valor: str) -> str:
    return valor.strip().upper()


def minusculas(valor: str) -> str:
    return valor.strip().lower()


def positivo(valor: float) -> float:
    if valor <= 0:
        raise ValueError("La cantidad debe ser mayor que cero")
    return valor


class Asesoria(Base):
    __tablename__ = "asesorias"
    __table_args__ = (en_lista("plan_suscripcion", PLANES, "ck_asesorias_plan"),)

    _cif = Column("cif", String(9), primary_key=True)
    cif = acceso("_cif", mayusculas)
    id = acceso("_cif", mayusculas)
    _razon_social = Column("razon_social", String(150), nullable=False)
    razon_social = acceso("_razon_social")
    _email_contacto = Column("email_contacto", String(120), nullable=False)
    email_contacto = acceso("_email_contacto")
    _codigo_invitacion = Column("codigo_invitacion", String(12), unique=True, nullable=False)
    codigo_invitacion = acceso("_codigo_invitacion")
    _plan_suscripcion = Column("plan_suscripcion", String(20), nullable=False, default="basico")
    plan_suscripcion = acceso("_plan_suscripcion")
    _activo = Column("activo", Boolean, nullable=False, default=True)
    activo = acceso("_activo")
    _created_at = Column("created_at", DateTime(timezone=True), default=ahora)
    created_at = acceso("_created_at")

    usuarios = relationship("Usuario", back_populates="asesoria", cascade="all, delete-orphan")
    gastos = relationship("Gasto", back_populates="asesoria")
    exportaciones = relationship("ExportacionContable", back_populates="asesoria")
    telefonos = relationship("TelefonoAsesoria", cascade="all, delete-orphan", order_by="TelefonoAsesoria._numero")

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

    _asesoria_cif = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif", ondelete="CASCADE"), primary_key=True)
    asesoria_cif = acceso("_asesoria_cif")
    _numero = Column("numero", String(20), primary_key=True)
    numero = acceso("_numero")
    _descripcion = Column("descripcion", String(40), nullable=True)
    descripcion = acceso("_descripcion")


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (en_lista("rol", ROLES, "ck_usuarios_rol"),)

    _id = Column("id", String(36), primary_key=True, default=generar_uuid)
    id = acceso("_id")
    _asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    asesoria_id = acceso("_asesoria_id")
    _email = Column("email", String(120), unique=True, nullable=False)
    email = acceso("_email", minusculas)
    _password_hash = Column("password_hash", String(60), nullable=False)  # bcrypt
    password_hash = acceso("_password_hash")
    _rol = Column("rol", String(20), nullable=False, default="AUTONOMO")
    rol = acceso("_rol")
    _nombre = Column("nombre", String(80), nullable=False)
    nombre = acceso("_nombre")
    _apellidos = Column("apellidos", String(120), nullable=True)
    apellidos = acceso("_apellidos")
    _activo = Column("activo", Boolean, nullable=False, default=True)
    activo = acceso("_activo")
    _created_at = Column("created_at", DateTime(timezone=True), default=ahora)
    created_at = acceso("_created_at")

    asesoria = relationship("Asesoria", back_populates="usuarios")
    perfil_autonomo = relationship(
        "ClienteAutonomo",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="ClienteAutonomo._usuario_id",
    )
    empleo = relationship("EmpleadoCliente", back_populates="usuario", uselist=False, cascade="all, delete-orphan")

    @property
    def es_gestor(self) -> bool:
        return self.rol in ("ADMIN", "ASESOR")

    @property
    def cliente_titular_id(self) -> str | None:
        """El autónomo al que pertenecen sus gastos: él mismo o quien lo tiene a su cargo."""
        if self.perfil_autonomo:
            return self.perfil_autonomo.id
        return self.empleo.cliente_id if self.empleo else None

    def comprobar_contrasena(self, contrasena: str) -> bool:
        return verify_password(contrasena, self.password_hash)

    def puede_gestionar(self, otro: "Usuario") -> bool:
        if self.id == otro.id:
            return True
        return self.es_gestor and not otro.es_gestor and self.asesoria_id == otro.asesoria_id


class ClienteAutonomo(Base):
    __tablename__ = "clientes_autonomos"

    _id = Column("id", String(36), primary_key=True, default=generar_uuid)
    id = acceso("_id")
    _usuario_id = Column("usuario_id", String(36), ForeignKey("usuarios.id"), unique=True, nullable=False)
    usuario_id = acceso("_usuario_id")
    _asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    asesoria_id = acceso("_asesoria_id")
    _gestor_id = Column("gestor_id", String(36), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    gestor_id = acceso("_gestor_id")
    _nif = Column("nif", String(9), unique=True, nullable=False, index=True)
    nif = acceso("_nif", mayusculas)
    _nombre_fiscal = Column("nombre_fiscal", String(150), nullable=False)
    nombre_fiscal = acceso("_nombre_fiscal")
    _actividad_iae = Column("actividad_iae", String(120), nullable=True)
    actividad_iae = acceso("_actividad_iae")
    _telefono = Column("telefono", String(20), nullable=True)
    telefono = acceso("_telefono")
    _domicilio_fiscal = Column("domicilio_fiscal", String(200), nullable=True)
    domicilio_fiscal = acceso("_domicilio_fiscal")
    _recordatorios = Column("recordatorios", Boolean, nullable=False, default=True)
    recordatorios = acceso("_recordatorios")
    _fecha_alta = Column("fecha_alta", DateTime(timezone=True), default=ahora)
    fecha_alta = acceso("_fecha_alta")

    usuario = relationship("Usuario", back_populates="perfil_autonomo", foreign_keys=[_usuario_id])
    gestor = relationship("Usuario", foreign_keys=[_gestor_id])
    gastos = relationship("Gasto", back_populates="cliente", cascade="all, delete-orphan")
    empleados = relationship("EmpleadoCliente", back_populates="cliente", cascade="all, delete-orphan")


class EmpleadoCliente(Base):
    """Personas a cargo de un autónomo que también suben gastos a su nombre."""

    __tablename__ = "empleados_cliente"

    _usuario_id = Column("usuario_id", String(36), ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    usuario_id = acceso("_usuario_id")
    _cliente_id = Column("cliente_id", String(36), ForeignKey("clientes_autonomos.id", ondelete="CASCADE"), nullable=False, index=True)
    cliente_id = acceso("_cliente_id")
    _puesto = Column("puesto", String(60), nullable=True)
    puesto = acceso("_puesto")

    usuario = relationship("Usuario", back_populates="empleo")
    cliente = relationship("ClienteAutonomo", back_populates="empleados")


class CuentaPgc(Base):
    __tablename__ = "cuentas_pgc"

    _codigo = Column("codigo", String(10), primary_key=True)
    codigo = acceso("_codigo")
    id = acceso("_codigo")
    _descripcion = Column("descripcion", String(150), nullable=False)
    descripcion = acceso("_descripcion")
    _tipo_cuenta = Column("tipo_cuenta", String(30), nullable=False, default="gasto")
    tipo_cuenta = acceso("_tipo_cuenta")
    _cuenta_asociada_iva = Column("cuenta_asociada_iva", String(10), nullable=True)
    cuenta_asociada_iva = acceso("_cuenta_asociada_iva")


class CategoriaGasto(Base):
    __tablename__ = "categorias_gasto"

    _nombre = Column("nombre", String(60), primary_key=True)
    nombre = acceso("_nombre")
    id = acceso("_nombre")
    _cuenta_pgc_defecto_id = Column("cuenta_pgc_defecto", String(10), ForeignKey("cuentas_pgc.codigo"), nullable=False)
    cuenta_pgc_defecto_id = acceso("_cuenta_pgc_defecto_id")
    _descripcion = Column("descripcion", Text, nullable=True)
    descripcion = acceso("_descripcion")
    _requiere_justificacion_finde = Column("requiere_justificacion_finde", Boolean, nullable=False, default=True)
    requiere_justificacion_finde = acceso("_requiere_justificacion_finde")
    _es_manutencion = Column("es_manutencion", Boolean, nullable=False, default=False)
    es_manutencion = acceso("_es_manutencion")
    _no_afecto = Column("no_afecto", Boolean, nullable=False, default=False)
    no_afecto = acceso("_no_afecto")
    _deducible_irpf_pct = Column("deducible_irpf_pct", Numeric(5, 2, asdecimal=False), nullable=False, default=100)
    deducible_irpf_pct = acceso("_deducible_irpf_pct")
    _deducible_iva_pct = Column("deducible_iva_pct", Numeric(5, 2, asdecimal=False), nullable=False, default=100)
    deducible_iva_pct = acceso("_deducible_iva_pct")

    cuenta_pgc_defecto = relationship("CuentaPgc")


class Gasto(Base):
    __tablename__ = "gastos"
    __table_args__ = (
        en_lista("tipo_documento", TIPOS_DOCUMENTO, "ck_gastos_tipo_documento"),
        en_lista("estado_semaforo", SEMAFOROS, "ck_gastos_semaforo"),
        en_lista("estado", ESTADOS_GASTO, "ck_gastos_estado"),
    )

    _id = Column("id", String(36), primary_key=True, default=generar_uuid)
    id = acceso("_id")
    _cliente_id = Column("cliente_id", String(36), ForeignKey("clientes_autonomos.id"), nullable=False, index=True)
    cliente_id = acceso("_cliente_id")
    _asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    asesoria_id = acceso("_asesoria_id")
    # Los atributos conservan el nombre que usa la API; la columna es la clave ajena.
    _categoria = Column("categoria", String(60), ForeignKey("categorias_gasto.nombre"), nullable=False)
    categoria = acceso("_categoria")
    _cuenta_pgc = Column(
        "cuenta_pgc", String(10), ForeignKey("cuentas_pgc.codigo"), nullable=False, default="629"
    )
    cuenta_pgc = acceso("_cuenta_pgc")
    _exportacion_id = Column(
        "exportacion_id", String(36), ForeignKey("exportaciones_contables.id", ondelete="SET NULL"), nullable=True, index=True
    )
    exportacion_id = acceso("_exportacion_id")

    _tipo_documento = Column("tipo_documento", String(30), nullable=False, default="ticket")
    tipo_documento = acceso("_tipo_documento")
    _fecha_emision = Column("fecha_emision", DateTime(timezone=True), nullable=False)  # incluye la hora
    fecha_emision = acceso("_fecha_emision")
    _nif_emisor = Column("nif_emisor", String(20), nullable=True)  # NIF, NIE, CIF o NIF-IVA extranjero
    nif_emisor = acceso("_nif_emisor")
    _razon_social_emisor = Column("razon_social_emisor", String(150), nullable=False)
    razon_social_emisor = acceso("_razon_social_emisor")
    _nif_receptor = Column("nif_receptor", String(9), nullable=True)
    nif_receptor = acceso("_nif_receptor")

    _base_imponible = Column("base_imponible", importe(), nullable=False)
    base_imponible = acceso("_base_imponible")
    _tipo_iva = Column("tipo_iva", Integer, nullable=False, default=21)
    tipo_iva = acceso("_tipo_iva")
    _cuota_iva = Column("cuota_iva", importe(), nullable=False)
    cuota_iva = acceso("_cuota_iva")
    _total = Column("total", importe(), nullable=False)
    total = acceso("_total")

    _estado_semaforo = Column("estado_semaforo", String(20), nullable=False, default="verde")
    estado_semaforo = acceso("_estado_semaforo")
    _estado = Column("estado", String(40), nullable=False, default=estado_inicial)
    estado = acceso("_estado")
    _motivo_riesgo = Column("motivo_riesgo", Text, nullable=True)
    motivo_riesgo = acceso("_motivo_riesgo")

    _url_documento = Column("url_documento", Text, nullable=True)
    url_documento = acceso("_url_documento")
    _hash_sha256 = Column("hash_sha256", String(64), nullable=True)
    hash_sha256 = acceso("_hash_sha256")
    _enviado_en = Column("enviado_en", DateTime(timezone=True), nullable=True)
    enviado_en = acceso("_enviado_en")
    _created_at = Column("created_at", DateTime(timezone=True), default=ahora)
    created_at = acceso("_created_at")

    asesoria = relationship("Asesoria", back_populates="gastos")
    cliente = relationship("ClienteAutonomo", back_populates="gastos")
    exportacion = relationship("ExportacionContable", back_populates="gastos")
    justificacion = relationship("JustificacionFiscal", back_populates="gasto", uselist=False, cascade="all, delete-orphan")
    revisiones = relationship("RevisionGestor", back_populates="gasto", cascade="all, delete-orphan")
    lineas = relationship("LineaGasto", cascade="all, delete-orphan", order_by="LineaGasto._numero")

    def justificar(self, motivo: str, nif_cliente: str | None = None, nombre_cliente: str | None = None) -> None:
        if not self.justificacion:
            self.justificacion = JustificacionFiscal()
        self.justificacion.motivo_profesional = motivo
        self.justificacion.nif_cliente_reunion = nif_cliente
        self.justificacion.nombre_cliente_reunion = nombre_cliente
        self.justificacion.fecha_registro = ahora()
        if self.estado_semaforo == "amarillo":
            self.estado = "AMARILLO_JUSTIFICADO"

    def revisar(self, decision: str, comentario: str | None = None, gestor_id: str | None = None) -> None:
        if decision == "aprobado":
            self.estado_semaforo, self.estado, self.motivo_riesgo = "verde", "APROBADO_GESTOR", None
        elif decision == "rechazado":
            self.estado_semaforo, self.estado = "rojo", "ROJO_NO_DEDUCIBLE"
            self.motivo_riesgo = comentario or "Rechazado por el asesor contable"
        else:
            return
        self.revisiones.append(RevisionGestor(decision=decision.upper(), comentario=comentario, gestor_id=gestor_id))

    def deducibilidad(self) -> tuple[float, float]:
        """Base deducible en IRPF y cuota de IVA deducible."""
        if self.estado_semaforo == "rojo" or self.categoria == "multas":
            return 0.0, 0.0
        if self.categoria == "restauracion":
            base = min(self.base_imponible, LIMITE_MANUTENCION)
            return round(base, 2), round(base * self.tipo_iva / 100.0, 2)
        porcentaje_iva = 0.5 if self.categoria == "combustible" else 1.0
        return round(self.base_imponible, 2), round(self.cuota_iva * porcentaje_iva, 2)


class LineaGasto(Base):
    """Línea de detalle de una factura. Un ticket simplificado puede no tener ninguna."""

    __tablename__ = "lineas_gasto"

    _gasto_id = Column("gasto_id", String(36), ForeignKey("gastos.id", ondelete="CASCADE"), primary_key=True)
    gasto_id = acceso("_gasto_id")
    _numero = Column("numero", Integer, primary_key=True)
    numero = acceso("_numero")
    _descripcion = Column("descripcion", String(200), nullable=False)
    descripcion = acceso("_descripcion")
    _cantidad = Column("cantidad", importe(10), nullable=False, default=1)
    cantidad = acceso("_cantidad", positivo)
    _precio_unitario = Column("precio_unitario", importe(), nullable=False)
    precio_unitario = acceso("_precio_unitario")
    _tipo_iva = Column("tipo_iva", Integer, nullable=False, default=21)
    tipo_iva = acceso("_tipo_iva")

    @property
    def importe(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)


class JustificacionFiscal(Base):
    __tablename__ = "justificaciones_fiscales"

    _id = Column("id", String(36), primary_key=True, default=generar_uuid)
    id = acceso("_id")
    _gasto_id = Column("gasto_id", String(36), ForeignKey("gastos.id"), unique=True, nullable=False)
    gasto_id = acceso("_gasto_id")
    _pregunta_asesor = Column("pregunta_asesor", Text, nullable=True)
    pregunta_asesor = acceso("_pregunta_asesor")
    _motivo_profesional = Column("motivo_profesional", Text, nullable=False)
    motivo_profesional = acceso("_motivo_profesional")
    _nombre_cliente_reunion = Column("nombre_cliente_reunion", String(150), nullable=True)
    nombre_cliente_reunion = acceso("_nombre_cliente_reunion")
    _nif_cliente_reunion = Column("nif_cliente_reunion", String(9), nullable=True)
    nif_cliente_reunion = acceso("_nif_cliente_reunion")
    _fecha_registro = Column("fecha_registro", DateTime(timezone=True), default=ahora)
    fecha_registro = acceso("_fecha_registro")

    gasto = relationship("Gasto", back_populates="justificacion")


class RevisionGestor(Base):
    __tablename__ = "revisiones_gestor"
    __table_args__ = (en_lista("decision", DECISIONES, "ck_revisiones_decision"),)

    _id = Column("id", String(36), primary_key=True, default=generar_uuid)
    id = acceso("_id")
    _gasto_id = Column("gasto_id", String(36), ForeignKey("gastos.id"), nullable=False, index=True)
    gasto_id = acceso("_gasto_id")
    # Admite NULL mientras el endpoint de revisión no exija iniciar sesión.
    _gestor_id = Column("gestor_id", String(36), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    gestor_id = acceso("_gestor_id")
    _decision = Column("decision", String(20), nullable=False)
    decision = acceso("_decision")
    _comentario = Column("comentario", Text, nullable=True)
    comentario = acceso("_comentario")
    _fecha = Column("fecha", DateTime(timezone=True), default=ahora)
    fecha = acceso("_fecha")

    gasto = relationship("Gasto", back_populates="revisiones")
    gestor = relationship("Usuario")


class ExportacionContable(Base):
    __tablename__ = "exportaciones_contables"
    __table_args__ = (
        en_lista("formato", FORMATOS_EXPORTACION, "ck_exportaciones_formato"),
    )

    _id = Column("id", String(36), primary_key=True, default=generar_uuid)
    id = acceso("_id")
    _asesoria_id = Column("asesoria_cif", String(9), ForeignKey("asesorias.cif"), nullable=False, index=True)
    asesoria_id = acceso("_asesoria_id")
    _gestor_id = Column("gestor_id", String(36), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    gestor_id = acceso("_gestor_id")
    _cliente_id = Column("cliente_id", String(36), ForeignKey("clientes_autonomos.id", ondelete="SET NULL"), nullable=True)
    cliente_id = acceso("_cliente_id")
    _inicio_periodo = Column("inicio_periodo", Date, nullable=False)  # primer día del trimestre exportado
    inicio_periodo = acceso("_inicio_periodo")
    _formato = Column("formato", String(20), nullable=False, default="CSV")
    formato = acceso("_formato")
    _num_asientos = Column("num_asientos", Integer, nullable=False, default=0)
    num_asientos = acceso("_num_asientos")
    _total_importe = Column("total_importe", importe(14), nullable=False, default=0.0)
    total_importe = acceso("_total_importe")
    _url_descarga = Column("url_descarga", Text, nullable=True)
    url_descarga = acceso("_url_descarga")
    _fecha_exportacion = Column("fecha_exportacion", DateTime(timezone=True), nullable=False, default=ahora)
    fecha_exportacion = acceso("_fecha_exportacion")
    created_at = acceso("_fecha_exportacion")

    asesoria = relationship("Asesoria", back_populates="exportaciones")
    gastos = relationship("Gasto", back_populates="exportacion")

    @property
    def trimestre(self) -> int:
        return (self.inicio_periodo.month - 1) // 3 + 1

    @property
    def anio(self) -> int:
        return self.inicio_periodo.year
