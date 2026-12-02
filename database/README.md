# Base de datos · FacturaMétrica

PostgreSQL 15 en Docker; SQLite en desarrollo y pruebas. Nueve tablas, las del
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
| `clientes_autonomos` | Datos fiscales del autónomo y gestor asignado |
| `cuentas_pgc` | Cuentas del Plan General Contable |
| `categorias_gasto` | Reglas y porcentajes deducibles por categoría |
| `gastos` | Comprobantes, semáforo y estado |
| `justificaciones_fiscales` | Respuesta al Asesor Fiscal Virtual (1:1 con el gasto) |
| `revisiones_gestor` | Aprobaciones y rechazos |
| `exportaciones_contables` | Lotes contables generados |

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

- Las claves son `VARCHAR(36)`: UUID en los registros normales, identificadores legibles en los datos
  de prueba y el propio código en los catálogos (`629`, `combustible`).
- Los `ENUM` del diagrama se implementan como `VARCHAR` con restricción `CHECK` (igual en PostgreSQL y SQLite).
- `fecha_emision` guarda fecha y hora.
- `revisiones_gestor.gestor_id` admite `NULL` hasta que el endpoint de revisión exija iniciar sesión.

## Si tenías una base de datos anterior

El esquema ha cambiado y todavía no hay migraciones. Borra `backend/factura_metrica.db`, o en Docker
ejecuta `docker compose down -v` (elimina los datos del volumen), y vuelve a arrancar.
