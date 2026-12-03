from typing import Optional

from fastapi import Depends, FastAPI, Header
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.dependencias import obtener_usuario_actual, solo_gestor
from app.api.v1.endpoints import asesorias, auth, clientes, exportaciones, gastos, ocr
from app.db.base import Base
from app.db.session import engine, get_db, SessionLocal
from app.db.catalogos import cargar_catalogos
import app.models  # noqa: F401
from app.models import Usuario

# Inicializar tablas de la base de datos
Base.metadata.create_all(bind=engine)
with SessionLocal() as sesion_inicial:
    cargar_catalogos(sesion_inicial)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rutas API v1
app.include_router(auth.router, prefix=settings.API_V1_STR, tags=["Autenticación & RBAC"])
app.include_router(asesorias.router, prefix=settings.API_V1_STR, tags=["Asesorías"])
app.include_router(ocr.router, prefix=settings.API_V1_STR, tags=["OCR Comprobantes"])
app.include_router(gastos.router, prefix=settings.API_V1_STR, tags=["Gastos & Reglas Fiscales"])
app.include_router(clientes.router, prefix=settings.API_V1_STR, tags=["Clientes Autónomos"])
app.include_router(exportaciones.router, prefix=settings.API_V1_STR, tags=["Exportaciones Contables"])


@app.get("/health", tags=["Estado"])
def health_check():
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
    }


@app.post(f"{settings.API_V1_STR}/demo/poblar", tags=["Demostración"])
def poblar_datos_demo(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    """Carga los datos de prueba. Con la base vacía no pide token; después, solo un gestor."""
    from app.db.seed import poblar_datos_prueba
    if db.query(Usuario).first():
        solo_gestor(obtener_usuario_actual(authorization, db))
    poblar_datos_prueba(db)
    return {"status": "ok", "message": "Datos de prueba inicializados correctamente"}
