# FacturaMétrica 📊🧾

**Digitalización de gastos y filtro fiscal preventivo para autónomos y sus asesorías.**

Proyecto Intermodular · 2º de Desarrollo de Aplicaciones Multiplataforma (DAM) · I.E.S. Albarregas (Mérida).

**Autores:** Lucía Garrido Chocarro y Hugo Pérez Muñoz.

## Estado actual (1ª evaluación)

| Parte | Estado |
|---|---|
| App Expo (autónomo y gestor) | Funciona sola, con datos de prueba guardados en el dispositivo |
| API FastAPI | Autenticación, gastos, clientes, OCR y exportación |
| Base de datos | 12 tablas y una vista, scripts SQL y datos de prueba |
| Conexión app ↔ API | **Pendiente.** Solo el OCR puede usar la API (opcional); sin configurarla, el OCR es simulado |

## Estructura del repositorio

```
factura-metrica/    App React Native + Expo + TypeScript (Android, iOS y web)
backend/            API FastAPI + SQLAlchemy y sus pruebas
database/           Esquema SQL y datos de prueba
documentacion/      Diagramas: entidad-relación, relacional, clases y flujo
TAREAS/             Manuales, memoria y material de investigación
Post redes/         Material de difusión
docker-compose.yml  API + PostgreSQL 15
```

## Documentación

- [Documentación de la 1ª evaluación](./docs): memoria E1, decisiones, planes y evidencias
- [Manual de usuario](./TAREAS/MANUAL_USUARIO.md)
- [Manual de instalación](./TAREAS/MANUAL_INSTALACION.md)
- [Manual del programador](./TAREAS/MANUAL_PROGRAMADOR.md)
- [Base de datos](./database/README.md)
- [Diagramas](./documentacion/diagramas)
- [Investigación inicial](./TAREAS/investigacion)
- [Guía de contribución](./CONTRIBUTING.md)

## Arrancar

App:

```bash
cd factura-metrica
npm install
npm start        # pulsa w para abrir en el navegador, o escanea el QR con Expo Go
```

API (documentación en <http://localhost:8000/docs>):

```bash
cd backend
pip install -r requirements.txt
python -m app.db.seed                        # crea las tablas y los datos de prueba
uvicorn app.main:app --reload --port 8000
```

API y PostgreSQL con Docker:

```bash
docker compose up -d --build
```

La base de datos de Docker empieza vacía. Para poder iniciar sesión, carga los datos de prueba una vez
(también desde el botón *Try it out* de <http://localhost:8000/docs>):

```bash
curl -X POST http://localhost:8000/api/v1/demo/poblar
```

Sin token solo funciona mientras la base esté vacía. El resto de endpoints con datos piden el token del
login (`Authorization: Bearer <token>`; en Swagger, campo `authorization` con `Bearer <token>`).

## Probar

```bash
cd factura-metrica && npm test && npm run typecheck && npm run lint
cd backend && python -m pytest
```

## Ramas

`main` es la versión estable, `develop` la de trabajo y `feature/<nombre>` cada funcionalidad.
Detalle en la [guía de contribución](./CONTRIBUTING.md).
