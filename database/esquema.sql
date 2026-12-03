-- Generado con `python -m app.db.exportar_sql`. No editar a mano.
-- Esquema de FacturaMétrica para PostgreSQL 15.

CREATE TABLE asesorias (
    cif VARCHAR(9) NOT NULL,
    razon_social VARCHAR(150) NOT NULL,
    email_contacto VARCHAR(120) NOT NULL,
    codigo_invitacion VARCHAR(12) NOT NULL,
    plan_suscripcion VARCHAR(20) NOT NULL,
    activo BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (cif),
    CONSTRAINT ck_asesorias_plan CHECK (plan_suscripcion IN ('basico', 'profesional')),
    UNIQUE (codigo_invitacion)
);

CREATE TABLE cuentas_pgc (
    codigo VARCHAR(10) NOT NULL,
    descripcion VARCHAR(150) NOT NULL,
    tipo_cuenta VARCHAR(30) NOT NULL,
    cuenta_asociada_iva VARCHAR(10),
    PRIMARY KEY (codigo)
);

CREATE TABLE categorias_gasto (
    nombre VARCHAR(60) NOT NULL,
    cuenta_pgc_defecto VARCHAR(10) NOT NULL,
    descripcion TEXT,
    requiere_justificacion_finde BOOLEAN NOT NULL,
    es_manutencion BOOLEAN NOT NULL,
    no_afecto BOOLEAN NOT NULL,
    deducible_irpf_pct NUMERIC(5, 2) NOT NULL,
    deducible_iva_pct NUMERIC(5, 2) NOT NULL,
    PRIMARY KEY (nombre),
    FOREIGN KEY(cuenta_pgc_defecto) REFERENCES cuentas_pgc (codigo)
);

CREATE TABLE telefonos_asesoria (
    asesoria_cif VARCHAR(9) NOT NULL,
    numero VARCHAR(20) NOT NULL,
    descripcion VARCHAR(40),
    PRIMARY KEY (asesoria_cif, numero),
    FOREIGN KEY(asesoria_cif) REFERENCES asesorias (cif) ON DELETE CASCADE
);

CREATE TABLE usuarios (
    id VARCHAR(36) NOT NULL,
    asesoria_cif VARCHAR(9) NOT NULL,
    email VARCHAR(120) NOT NULL,
    password_hash VARCHAR(60) NOT NULL,
    rol VARCHAR(20) NOT NULL,
    nombre VARCHAR(80) NOT NULL,
    apellidos VARCHAR(120),
    activo BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT ck_usuarios_rol CHECK (rol IN ('ADMIN', 'ASESOR', 'AUTONOMO')),
    FOREIGN KEY(asesoria_cif) REFERENCES asesorias (cif),
    UNIQUE (email)
);

CREATE INDEX ix_usuarios_asesoria_cif ON usuarios (asesoria_cif);

CREATE TABLE clientes_autonomos (
    id VARCHAR(36) NOT NULL,
    usuario_id VARCHAR(36) NOT NULL,
    asesoria_cif VARCHAR(9) NOT NULL,
    gestor_id VARCHAR(36),
    nif VARCHAR(9) NOT NULL,
    nombre_fiscal VARCHAR(150) NOT NULL,
    actividad_iae VARCHAR(120),
    telefono VARCHAR(20),
    domicilio_fiscal VARCHAR(200),
    recordatorios BOOLEAN NOT NULL,
    fecha_alta TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    UNIQUE (usuario_id),
    FOREIGN KEY(usuario_id) REFERENCES usuarios (id),
    FOREIGN KEY(asesoria_cif) REFERENCES asesorias (cif),
    FOREIGN KEY(gestor_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE INDEX ix_clientes_autonomos_asesoria_cif ON clientes_autonomos (asesoria_cif);

CREATE UNIQUE INDEX ix_clientes_autonomos_nif ON clientes_autonomos (nif);

CREATE TABLE empleados_cliente (
    usuario_id VARCHAR(36) NOT NULL,
    cliente_id VARCHAR(36) NOT NULL,
    puesto VARCHAR(60),
    PRIMARY KEY (usuario_id),
    FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE,
    FOREIGN KEY(cliente_id) REFERENCES clientes_autonomos (id) ON DELETE CASCADE
);

CREATE INDEX ix_empleados_cliente_cliente_id ON empleados_cliente (cliente_id);

CREATE TABLE exportaciones_contables (
    id VARCHAR(36) NOT NULL,
    asesoria_cif VARCHAR(9) NOT NULL,
    gestor_id VARCHAR(36),
    cliente_id VARCHAR(36),
    inicio_periodo DATE NOT NULL,
    formato VARCHAR(20) NOT NULL,
    num_asientos INTEGER NOT NULL,
    total_importe NUMERIC(14, 2) NOT NULL,
    url_descarga TEXT,
    fecha_exportacion TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_exportaciones_formato CHECK (formato IN ('CSV', 'JSON', 'A3', 'SAGE')),
    FOREIGN KEY(asesoria_cif) REFERENCES asesorias (cif),
    FOREIGN KEY(gestor_id) REFERENCES usuarios (id) ON DELETE SET NULL,
    FOREIGN KEY(cliente_id) REFERENCES clientes_autonomos (id) ON DELETE SET NULL
);

CREATE INDEX ix_exportaciones_contables_asesoria_cif ON exportaciones_contables (asesoria_cif);

CREATE TABLE gastos (
    id VARCHAR(36) NOT NULL,
    cliente_id VARCHAR(36) NOT NULL,
    asesoria_cif VARCHAR(9) NOT NULL,
    categoria VARCHAR(60) NOT NULL,
    cuenta_pgc VARCHAR(10) NOT NULL,
    exportacion_id VARCHAR(36),
    tipo_documento VARCHAR(30) NOT NULL,
    fecha_emision TIMESTAMP WITH TIME ZONE NOT NULL,
    nif_emisor VARCHAR(20),
    razon_social_emisor VARCHAR(150) NOT NULL,
    nif_receptor VARCHAR(9),
    base_imponible NUMERIC(12, 2) NOT NULL,
    tipo_iva INTEGER NOT NULL,
    cuota_iva NUMERIC(12, 2) NOT NULL,
    total NUMERIC(12, 2) NOT NULL,
    estado_semaforo VARCHAR(20) NOT NULL,
    estado VARCHAR(40) NOT NULL,
    motivo_riesgo TEXT,
    url_documento TEXT,
    hash_sha256 VARCHAR(64),
    enviado_en TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT ck_gastos_tipo_documento CHECK (tipo_documento IN ('ticket', 'factura_pdf', 'factura_imagen')),
    CONSTRAINT ck_gastos_semaforo CHECK (estado_semaforo IN ('verde', 'amarillo', 'rojo')),
    CONSTRAINT ck_gastos_estado CHECK (estado IN ('VERDE_DEDUCIBLE', 'AMARILLO_PENDIENTE_JUSTIFICACION', 'AMARILLO_JUSTIFICADO', 'ROJO_NO_DEDUCIBLE', 'APROBADO_GESTOR', 'EXPORTADO_CONTABILIZADO')),
    FOREIGN KEY(cliente_id) REFERENCES clientes_autonomos (id),
    FOREIGN KEY(asesoria_cif) REFERENCES asesorias (cif),
    FOREIGN KEY(categoria) REFERENCES categorias_gasto (nombre),
    FOREIGN KEY(cuenta_pgc) REFERENCES cuentas_pgc (codigo),
    FOREIGN KEY(exportacion_id) REFERENCES exportaciones_contables (id) ON DELETE SET NULL
);

CREATE INDEX ix_gastos_asesoria_cif ON gastos (asesoria_cif);

CREATE INDEX ix_gastos_cliente_id ON gastos (cliente_id);

CREATE INDEX ix_gastos_exportacion_id ON gastos (exportacion_id);

CREATE TABLE justificaciones_fiscales (
    id VARCHAR(36) NOT NULL,
    gasto_id VARCHAR(36) NOT NULL,
    pregunta_asesor TEXT,
    motivo_profesional TEXT NOT NULL,
    nombre_cliente_reunion VARCHAR(150),
    nif_cliente_reunion VARCHAR(9),
    fecha_registro TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    UNIQUE (gasto_id),
    FOREIGN KEY(gasto_id) REFERENCES gastos (id)
);

CREATE TABLE lineas_gasto (
    gasto_id VARCHAR(36) NOT NULL,
    numero INTEGER NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    cantidad NUMERIC(10, 2) NOT NULL,
    precio_unitario NUMERIC(12, 2) NOT NULL,
    tipo_iva INTEGER NOT NULL,
    PRIMARY KEY (gasto_id, numero),
    FOREIGN KEY(gasto_id) REFERENCES gastos (id) ON DELETE CASCADE
);

CREATE TABLE revisiones_gestor (
    id VARCHAR(36) NOT NULL,
    gasto_id VARCHAR(36) NOT NULL,
    gestor_id VARCHAR(36),
    decision VARCHAR(20) NOT NULL,
    comentario TEXT,
    fecha TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT ck_revisiones_decision CHECK (decision IN ('APROBADO', 'RECHAZADO')),
    FOREIGN KEY(gasto_id) REFERENCES gastos (id),
    FOREIGN KEY(gestor_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE INDEX ix_revisiones_gestor_gasto_id ON revisiones_gestor (gasto_id);

-- El trimestre y el año no se guardan: se calculan a partir del periodo exportado.
CREATE VIEW v_exportaciones AS
SELECT e.*,
       CAST(EXTRACT(QUARTER FROM e.inicio_periodo) AS INTEGER) AS trimestre,
       CAST(EXTRACT(YEAR FROM e.inicio_periodo) AS INTEGER) AS anio
FROM exportaciones_contables e;
