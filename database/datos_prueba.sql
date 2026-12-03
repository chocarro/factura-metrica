-- Generado con `python -m app.db.exportar_sql`. No editar a mano.
-- Datos de prueba (ficticios). Ejecutar después de esquema.sql.
-- Contraseñas de acceso: ver database/README.md.

BEGIN;

INSERT INTO asesorias (cif, razon_social, email_contacto, codigo_invitacion, plan_suscripcion, activo, created_at) VALUES
    ('B06123456', 'Asesoría Albarregas S.L.', 'contacto@albarregas.test', 'ALB2026', 'basico', TRUE, '2026-12-03 12:58:05'),
    ('B06654321', 'Gestoría Emérita S.L.', 'info@emerita.test', 'EMERITA', 'basico', TRUE, '2026-12-03 12:58:05');

INSERT INTO cuentas_pgc (codigo, descripcion, tipo_cuenta, cuenta_asociada_iva) VALUES
    ('602', 'Compras de otros aprovisionamientos', 'gasto', '472'),
    ('621', 'Arrendamientos y cánones', 'gasto', '472'),
    ('622', 'Reparaciones y conservación', 'gasto', '472'),
    ('623', 'Servicios de profesionales independientes', 'gasto', '472'),
    ('624', 'Transportes', 'gasto', '472'),
    ('625', 'Primas de seguros', 'gasto', NULL),
    ('627', 'Publicidad, propaganda y relaciones públicas', 'gasto', '472'),
    ('628', 'Suministros', 'gasto', '472'),
    ('629', 'Otros servicios', 'gasto', '472'),
    ('678', 'Gastos excepcionales', 'gasto', NULL),
    ('—', 'Sin cuenta contable (no deducible)', 'no_contabilizable', NULL);

INSERT INTO categorias_gasto (nombre, cuenta_pgc_defecto, descripcion, requiere_justificacion_finde, es_manutencion, no_afecto, deducible_irpf_pct, deducible_iva_pct) VALUES
    ('alojamiento', '629', 'Alojamiento', TRUE, FALSE, FALSE, 100, 100),
    ('combustible', '628', 'Combustible', TRUE, FALSE, FALSE, 100, 50),
    ('consumo_personal', '—', 'Consumo personal', FALSE, FALSE, TRUE, 0, 0),
    ('material_oficina', '602', 'Material de oficina', TRUE, FALSE, FALSE, 100, 100),
    ('multas', '678', 'Multas y sanciones', FALSE, FALSE, TRUE, 0, 0),
    ('otros', '629', 'Otros gastos', TRUE, FALSE, FALSE, 100, 100),
    ('publicidad', '627', 'Publicidad', TRUE, FALSE, FALSE, 100, 100),
    ('restauracion', '629', 'Restauración y dietas', TRUE, TRUE, FALSE, 100, 100),
    ('servicios_profesionales', '623', 'Servicios profesionales', TRUE, FALSE, FALSE, 100, 100),
    ('suministros', '628', 'Suministros (luz, agua, internet)', TRUE, FALSE, FALSE, 100, 100),
    ('transporte', '624', 'Transporte', TRUE, FALSE, FALSE, 100, 100);

INSERT INTO telefonos_asesoria (asesoria_cif, numero, descripcion) VALUES
    ('B06123456', '924300100', NULL),
    ('B06654321', '924300200', NULL);

INSERT INTO usuarios (id, asesoria_cif, email, password_hash, rol, nombre, apellidos, activo, created_at) VALUES
    ('usr-autonomo-ana', 'B06123456', 'ana@facturametrica.test', '$2b$12$NvlcYrRYYH8OuNYaODhNIOmD3CyJRgaR2CCzWJLCcggZ255F69T4y', 'AUTONOMO', 'Ana', 'Gómez Vega', TRUE, '2026-12-03 12:58:06'),
    ('usr-autonomo-carlos', 'B06123456', 'carlos@facturametrica.test', '$2b$12$NvlcYrRYYH8OuNYaODhNIOmD3CyJRgaR2CCzWJLCcggZ255F69T4y', 'AUTONOMO', 'Carlos', 'Martínez Solís', TRUE, '2026-12-03 12:58:06'),
    ('usr-autonomo-lucia', 'B06123456', 'lucia@facturametrica.test', '$2b$12$NvlcYrRYYH8OuNYaODhNIOmD3CyJRgaR2CCzWJLCcggZ255F69T4y', 'AUTONOMO', 'Lucía', 'Vega Gil', TRUE, '2026-12-03 12:58:06'),
    ('usr-autonomo-miguel', 'B06123456', 'miguel@facturametrica.test', '$2b$12$NvlcYrRYYH8OuNYaODhNIOmD3CyJRgaR2CCzWJLCcggZ255F69T4y', 'AUTONOMO', 'Miguel', 'Ruiz Ramos', FALSE, '2026-12-03 12:58:06'),
    ('usr-autonomo-pedro', 'B06123456', 'pedro@facturametrica.test', '$2b$12$NvlcYrRYYH8OuNYaODhNIOmD3CyJRgaR2CCzWJLCcggZ255F69T4y', 'AUTONOMO', 'Pedro', 'Sánchez Silva', TRUE, '2026-12-03 12:58:06'),
    ('usr-autonomo-rosa', 'B06123456', 'rosa@facturametrica.test', '$2b$12$NvlcYrRYYH8OuNYaODhNIOmD3CyJRgaR2CCzWJLCcggZ255F69T4y', 'AUTONOMO', 'Rosa', 'Gil Carrasco', TRUE, '2026-12-03 12:58:06'),
    ('usr-gestor-javier', 'B06123456', 'javier.gestor@facturametrica.test', '$2b$12$r8GifnooXV.4QTiEb0YjkOxrxyAHmLn3QJH3NIvlrMCstf02kAeKu', 'ASESOR', 'Javier', 'Pérez Gestor', TRUE, '2026-12-03 12:58:06'),
    ('usr-gestora-laura', 'B06123456', 'laura.gestora@facturametrica.test', '$2b$12$r8GifnooXV.4QTiEb0YjkOxrxyAHmLn3QJH3NIvlrMCstf02kAeKu', 'ADMIN', 'Laura', 'Gómez Gestora', TRUE, '2026-12-03 12:58:06'),
    ('usr-gestora-marta', 'B06654321', 'marta.gestora@facturametrica.test', '$2b$12$r8GifnooXV.4QTiEb0YjkOxrxyAHmLn3QJH3NIvlrMCstf02kAeKu', 'ADMIN', 'Marta', 'Sánchez Gestora', TRUE, '2026-12-03 12:58:06');

INSERT INTO clientes_autonomos (id, usuario_id, asesoria_cif, gestor_id, nif, nombre_fiscal, actividad_iae, telefono, domicilio_fiscal, recordatorios, fecha_alta) VALUES
    ('cli-ana-02', 'usr-autonomo-ana', 'B06123456', 'usr-gestora-laura', '87654321A', 'Ana Gómez Diseño Creativo', 'Diseño gráfico y web', '600333444', 'Calle Trajano 14, 06800 Mérida, Badajoz', TRUE, '2026-12-03 12:58:06'),
    ('cli-carlos-01', 'usr-autonomo-carlos', 'B06123456', 'usr-gestora-laura', '12345678Z', 'Carlos Martínez Fontanería', 'Fontanería e instalaciones', '600111222', 'Calle Trajano 14, 06800 Mérida, Badajoz', TRUE, '2026-12-03 12:58:06'),
    ('cli-lucia-04', 'usr-autonomo-lucia', 'B06123456', 'usr-gestora-laura', '78912345C', 'Lucía Vega Marketing', 'Servicios de publicidad y RR.PP.', '600777888', 'Calle Trajano 14, 06800 Mérida, Badajoz', TRUE, '2026-12-03 12:58:06'),
    ('cli-miguel-06', 'usr-autonomo-miguel', 'B06123456', 'usr-gestora-laura', '65498732E', 'Miguel Ruiz Fotografía', 'Servicios fotográficos', '600222333', 'Calle Trajano 14, 06800 Mérida, Badajoz', TRUE, '2026-12-03 12:58:06'),
    ('cli-pedro-03', 'usr-autonomo-pedro', 'B06123456', 'usr-gestora-laura', '45678912B', 'Pedro Sánchez Dev', 'Programación informática', '600555666', 'Calle Trajano 14, 06800 Mérida, Badajoz', TRUE, '2026-12-03 12:58:06'),
    ('cli-rosa-05', 'usr-autonomo-rosa', 'B06123456', 'usr-gestora-laura', '32165498D', 'Rosa Gil Abogados', 'Asesoría jurídica laboral', '600999000', 'Calle Trajano 14, 06800 Mérida, Badajoz', TRUE, '2026-12-03 12:58:06');

INSERT INTO gastos (id, cliente_id, asesoria_cif, categoria, cuenta_pgc, exportacion_id, tipo_documento, fecha_emision, nif_emisor, razon_social_emisor, nif_receptor, base_imponible, tipo_iva, cuota_iva, total, estado_semaforo, estado, motivo_riesgo, url_documento, hash_sha256, enviado_en, created_at) VALUES
    ('gst-carlos-01', 'cli-carlos-01', 'B06123456', 'material_oficina', '602', NULL, 'factura_pdf', '2026-11-28 12:58:06', 'B06123456', 'Papelería Albarregas S.L.', '12345678Z', 45.5, 21, 9.56, 55.06, 'verde', 'VERDE_DEDUCIBLE', NULL, NULL, NULL, NULL, '2026-12-03 12:58:06'),
    ('gst-carlos-02', 'cli-carlos-01', 'B06123456', 'restauracion', '629', NULL, 'ticket', '2026-11-30 12:58:06', 'B06654321', 'Restaurante El Puente Romano', NULL, 58.2, 10, 5.82, 64.02, 'amarillo', 'AMARILLO_JUSTIFICADO', 'Gasto en horario nocturno / fin de semana o exceso de manutención diaria', NULL, NULL, NULL, '2026-12-03 12:58:06'),
    ('gst-carlos-03', 'cli-carlos-01', 'B06123456', 'combustible', '628', NULL, 'ticket', '2026-12-01 12:58:06', 'A06987654', 'Estación de Servicio Vía de la Plata', '12345678Z', 60, 21, 12.6, 72.6, 'amarillo', 'AMARILLO_PENDIENTE_JUSTIFICACION', 'El combustible exige vehículo afecto a la actividad: IVA deducible al 50 % e IRPF solo con afectación exclusiva', NULL, NULL, NULL, '2026-12-03 12:58:06'),
    ('gst-carlos-04', 'cli-carlos-01', 'B06123456', 'multas', '678', NULL, 'ticket', '2026-12-02 12:58:06', 'P0608300J', 'Ayuntamiento de Mérida – Policía Local', '12345678Z', 100, 0, 0, 100, 'rojo', 'ROJO_NO_DEDUCIBLE', 'Las multas y sanciones administrativas no son deducibles según el art. 15 de la LIS', NULL, NULL, NULL, '2026-12-03 12:58:06');

INSERT INTO justificaciones_fiscales (id, gasto_id, pregunta_asesor, motivo_profesional, nombre_cliente_reunion, nif_cliente_reunion, fecha_registro) VALUES
    ('jst-carlos-01', 'gst-carlos-02', NULL, 'Almuerzo de trabajo con proveedor de fontanería para negociación de tarifas de tuberías de cobre', 'Distribuciones Hidráulicas del Guadiana S.L.', 'B06999888', '2026-12-03 12:58:06');

INSERT INTO revisiones_gestor (id, gasto_id, gestor_id, decision, comentario, fecha) VALUES
    ('rev-carlos-01', 'gst-carlos-04', 'usr-gestora-laura', 'RECHAZADO', 'Las multas no son gasto deducible', '2026-12-03 12:58:06');

COMMIT;
