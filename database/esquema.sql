-- Generado con `python -m app.db.exportar_sql`. No editar a mano.
-- Esquema de FacturaMétrica para PostgreSQL 15.

CREATE TABLE asesorias (
    id VARCHAR(36) NOT NULL,
    cif VARCHAR(9) NOT NULL,
    razon_social VARCHAR(150) NOT NULL,
    email_contacto VARCHAR(120) NOT NULL,
    telefono VARCHAR(20),
    codigo_invitacion VARCHAR(12) NOT NULL,
    plan_suscripcion VARCHAR(20) NOT NULL,
    activo BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT ck_asesorias_plan CHECK (plan_suscripcion IN ('basico', 'profesional')),
    UNIQUE (codigo_invitacion)
);

CREATE UNIQUE INDEX ix_asesorias_cif ON asesorias (cif);

CREATE TABLE cuentas_pgc (
    id VARCHAR(36) NOT NULL,
    codigo VARCHAR(10) NOT NULL,
    descripcion VARCHAR(150) NOT NULL,
    tipo_cuenta VARCHAR(30) NOT NULL,
    cuenta_asociada_iva VARCHAR(10),
    PRIMARY KEY (id),
    UNIQUE (codigo)
);

CREATE TABLE categorias_gasto (
    id VARCHAR(36) NOT NULL,
    cuenta_pgc_defecto_id VARCHAR(36) NOT NULL,
    nombre VARCHAR(60) NOT NULL,
    descripcion TEXT,
    requiere_justificacion_finde BOOLEAN NOT NULL,
    es_manutencion BOOLEAN NOT NULL,
    no_afecto BOOLEAN NOT NULL,
    deducible_irpf_pct NUMERIC(5, 2) NOT NULL,
    deducible_iva_pct NUMERIC(5, 2) NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(cuenta_pgc_defecto_id) REFERENCES cuentas_pgc (id),
    UNIQUE (nombre)
);

CREATE TABLE usuarios (
    id VARCHAR(36) NOT NULL,
    asesoria_id VARCHAR(36) NOT NULL,
    email VARCHAR(120) NOT NULL,
    password_hash VARCHAR(60) NOT NULL,
    rol VARCHAR(20) NOT NULL,
    nombre VARCHAR(80) NOT NULL,
    apellidos VARCHAR(120),
    activo BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT ck_usuarios_rol CHECK (rol IN ('ADMIN', 'ASESOR', 'AUTONOMO')),
    FOREIGN KEY(asesoria_id) REFERENCES asesorias (id)
);

CREATE INDEX ix_usuarios_asesoria_id ON usuarios (asesoria_id);

CREATE UNIQUE INDEX ix_usuarios_email ON usuarios (email);

CREATE TABLE clientes_autonomos (
    id VARCHAR(36) NOT NULL,
    usuario_id VARCHAR(36) NOT NULL,
    asesoria_id VARCHAR(36) NOT NULL,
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
    FOREIGN KEY(asesoria_id) REFERENCES asesorias (id),
    FOREIGN KEY(gestor_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE INDEX ix_clientes_autonomos_asesoria_id ON clientes_autonomos (asesoria_id);

CREATE UNIQUE INDEX ix_clientes_autonomos_nif ON clientes_autonomos (nif);

CREATE TABLE exportaciones_contables (
    id VARCHAR(36) NOT NULL,
    asesoria_id VARCHAR(36) NOT NULL,
    gestor_id VARCHAR(36),
    cliente_id VARCHAR(36),
    trimestre INTEGER NOT NULL,
    anio INTEGER NOT NULL,
    formato VARCHAR(20) NOT NULL,
    num_asientos INTEGER NOT NULL,
    total_importe NUMERIC(14, 2) NOT NULL,
    url_descarga TEXT,
    created_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT ck_exportaciones_trimestre CHECK (trimestre BETWEEN 1 AND 4),
    CONSTRAINT ck_exportaciones_formato CHECK (formato IN ('CSV', 'JSON', 'A3', 'SAGE')),
    FOREIGN KEY(asesoria_id) REFERENCES asesorias (id),
    FOREIGN KEY(gestor_id) REFERENCES usuarios (id) ON DELETE SET NULL,
    FOREIGN KEY(cliente_id) REFERENCES clientes_autonomos (id) ON DELETE SET NULL
);

CREATE INDEX ix_exportaciones_contables_asesoria_id ON exportaciones_contables (asesoria_id);

CREATE TABLE gastos (
    id VARCHAR(36) NOT NULL,
    cliente_id VARCHAR(36) NOT NULL,
    asesoria_id VARCHAR(36) NOT NULL,
    categoria_id VARCHAR(36) NOT NULL,
    cuenta_pgc_id VARCHAR(36) NOT NULL,
    exportacion_id VARCHAR(36),
    tipo_documento VARCHAR(30) NOT NULL,
    fecha_emision TIMESTAMP WITH TIME ZONE NOT NULL,
    nif_emisor VARCHAR(9),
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
    FOREIGN KEY(asesoria_id) REFERENCES asesorias (id),
    FOREIGN KEY(categoria_id) REFERENCES categorias_gasto (id),
    FOREIGN KEY(cuenta_pgc_id) REFERENCES cuentas_pgc (id),
    FOREIGN KEY(exportacion_id) REFERENCES exportaciones_contables (id) ON DELETE SET NULL
);

CREATE INDEX ix_gastos_asesoria_id ON gastos (asesoria_id);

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
