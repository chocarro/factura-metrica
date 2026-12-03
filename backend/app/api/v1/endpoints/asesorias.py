from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.dependencias import obtener_usuario_actual, solo_gestor
from app.db.session import get_db
from app.models.entities import Asesoria, Usuario
from app.repositories import asesoria_propia
from app.schemas.auth import AsesoriaResponse
from app.schemas.equipo import TelefonoDatos

router = APIRouter()


def mapear(a: Asesoria) -> AsesoriaResponse:
    return AsesoriaResponse(
        id=a.id,
        cif=a.cif,
        razonSocial=a.razon_social,
        emailContacto=a.email_contacto,
        telefono=a.telefono,
        codigoInvitacion=a.codigo_invitacion,
        activo=a.activo,
    )


@router.get("/asesorias", response_model=List[AsesoriaResponse])
def listar_asesorias(db: Session = Depends(get_db), usuario: Usuario = Depends(obtener_usuario_actual)):
    """Devuelve la asesoría del usuario: nadie puede listar las demás."""
    return [mapear(db.get(Asesoria, usuario.asesoria_id))]


@router.get("/asesorias/{cif}/telefonos", response_model=List[TelefonoDatos])
def listar_telefonos(cif: str, db: Session = Depends(get_db), usuario: Usuario = Depends(obtener_usuario_actual)):
    asesoria = asesoria_propia(db, usuario, cif)
    return [TelefonoDatos(numero=t.numero, descripcion=t.descripcion) for t in asesoria.telefonos]


@router.post("/asesorias/{cif}/telefonos", response_model=TelefonoDatos, status_code=status.HTTP_201_CREATED)
def anadir_telefono(cif: str, datos: TelefonoDatos, db: Session = Depends(get_db), gestor: Usuario = Depends(solo_gestor)):
    asesoria = asesoria_propia(db, gestor, cif)
    if any(t.numero == datos.numero for t in asesoria.telefonos):
        raise HTTPException(status_code=400, detail="Ese teléfono ya está dado de alta")
    asesoria.anadir_telefono(datos.numero, datos.descripcion)
    db.commit()
    return datos


@router.delete("/asesorias/{cif}/telefonos/{numero}", status_code=status.HTTP_204_NO_CONTENT)
def quitar_telefono(cif: str, numero: str, db: Session = Depends(get_db), gestor: Usuario = Depends(solo_gestor)):
    asesoria = asesoria_propia(db, gestor, cif)
    telefono = next((t for t in asesoria.telefonos if t.numero == numero), None)
    if not telefono:
        raise HTTPException(status_code=404, detail="Teléfono no encontrado")
    asesoria.telefonos.remove(telefono)
    db.commit()


@router.get("/asesorias/verificar-codigo/{codigo}", response_model=AsesoriaResponse)
def verificar_codigo_invitacion(codigo: str, db: Session = Depends(get_db)):
    """Verifica si un código de invitación de asesoría es válido para el registro de clientes."""
    codigo_limpio = codigo.strip().upper()
    asesoria = db.query(Asesoria).filter(
        Asesoria.codigo_invitacion == codigo_limpio,
        Asesoria.activo == True,  # noqa: E712
    ).first()
    if not asesoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Código de invitación no encontrado o asesoría inactiva",
        )
    return mapear(asesoria)
