"""Quién hace la petición y si puede hacerla (RF-01)."""
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decodificar_access_token
from app.db.session import get_db
from app.models.entities import Usuario


def no_autorizado(detalle: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detalle, headers={"WWW-Authenticate": "Bearer"})


def obtener_usuario_actual(
    authorization: Optional[str] = Header(None, description="Bearer <token>"),
    db: Session = Depends(get_db),
) -> Usuario:
    if not authorization or not authorization.startswith("Bearer "):
        raise no_autorizado("Falta el token de acceso")
    payload = decodificar_access_token(authorization.split(" ", 1)[1])
    if not payload or "sub" not in payload:
        raise no_autorizado("Token inválido o expirado")
    usuario = db.query(Usuario).filter(Usuario.id == payload["sub"]).first()
    if not usuario or not usuario.activo:
        raise no_autorizado("Usuario no encontrado o inactivo")
    return usuario


def solo_gestor(usuario: Usuario = Depends(obtener_usuario_actual)) -> Usuario:
    if not usuario.es_gestor:
        raise HTTPException(status_code=403, detail="Solo el gestor de la asesoría puede hacer esto")
    return usuario
