# Base de datos · FacturaMétrica

PostgreSQL 15 en Docker; SQLite en desarrollo y pruebas. Doce tablas y una vista, las del
[diagrama relacional](../documentacion/diagramas/diagrama-relacional.png) y del
[diagrama entidad-relación](../documentacion/diagramas/diagrama-entidad-relacion.png).

| Archivo | Qué es |
|---|---|
| [`esquema.sql`](./esquema.sql) | Tablas, claves, restricciones e índices |
| [`datos_prueba.sql`](./datos_prueba.sql) | Catálogos fiscales y datos de prueba ficticios |

La fuente son los modelos de `backend/app/models/entities.py`. Los dos `.sql` se generan con
`python -m app.db.exportar_sql` (desde `backend/`) y una prueba avisa si `esquema.sql` se queda atrás.

## Tablas

| Tabla | Contenido |
|---|---|
| `asesorias` | Despachos (cada uno es un inquilino aislado) |
| `usuarios` | Acceso y rol: `ADMIN`, `ASESOR` o `AUTONOMO` |
| `telefonos_asesoria` | Teléfonos de cada despacho (puede haber varios) |
| `clientes_autonomos` | Datos fiscales del autónomo y gestor asignado |
| `empleados_cliente` | Personas a cargo de un autónomo |
| `cuentas_pgc` | Cuentas del Plan General Contable |
| `categorias_gasto` | Reglas y porcentajes deducibles por categoría |
| `gastos` | Comprobantes, semáforo y estado |
| `lineas_gasto` | Líneas de detalle de una factura |
| `justificaciones_fiscales` | Respuesta al Asesor Fiscal Virtual (1:1 con el gasto) |
| `revisiones_gestor` | Aprobaciones y rechazos |
| `exportaciones_contables` | Lotes contables generados |
| `v_exportaciones` (vista) | Los lotes con el trimestre y el año calculados |

## Cargar en PostgreSQL

Desde la raíz del repositorio, sobre una base de datos vacía:

```bash
docker run -d --name fm-sql -e POSTGRES_PASSWORD=local postgres:15-alpine
docker exec -i fm-sql psql -U postgres -v ON_ERROR_STOP=1 < database/esquema.sql
docker exec -i fm-sql psql -U postgres -v ON_ERROR_STOP=1 < database/datos_prueba.sql
```

En PowerShell, que no admite `<`:

```powershell
Get-Content -Raw -Encoding UTF8 database/esquema.sql | docker exec -i fm-sql psql -U postgres -v ON_ERROR_STOP=1
```

Usuarios de prueba: `laura.gestora@facturametrica.test` / `Gestor2026!` y
`carlos@facturametrica.test` / `Cliente2026!`.

## Decisiones de diseño

- Clave natural cuando existe y no cambia: `asesorias.cif`, `cuentas_pgc.codigo` y `categorias_gasto.nombre`.
  El resto usa `VARCHAR(36)` (UUID, o identificadores legibles en los datos de prueba); el NIF del autónomo
  es `UNIQUE`.
- `usuarios.email` es `UNIQUE`: dos cuentas no pueden compartir correo.
- `nif_emisor` admite NIF, NIE, CIF y NIF-IVA extranjero.
- De cada exportación se guardan la fecha en que se hizo y el primer día del trimestre exportado (un 4º
  trimestre se exporta en enero, así que no se puede deducir de la fecha). Trimestre y año se calculan.
- Una factura puede tener líneas (`lineas_gasto`); un ticket simplificado puede no tener ninguna.
- Los `ENUM` del diagrama se implementan como `VARCHAR` con restricción `CHECK` (igual en PostgreSQL y SQLite).
- `fecha_emision` guarda fecha y hora.
- `revisiones_gestor.gestor_id` admite `NULL` para conservar la revisión si se borra la cuenta del gestor.

## Si tenías una base de datos anterior

El esquema ha cambiado y todavía no hay migraciones. Borra `backend/factura_metrica.db`, o en Docker
ejecuta `docker compose down -v` (elimina los datos del volumen), y vuelve a arrancar.
