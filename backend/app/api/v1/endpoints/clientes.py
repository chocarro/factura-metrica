from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.dependencias import obtener_usuario_actual, solo_gestor
from app.core.security import hash_password
from app.db.session import get_db
from app.models.entities import ClienteAutonomo, EmpleadoCliente, Usuario
from app.repositories import RepositorioClientes, asesoria_propia
from app.schemas.cliente import ClienteCreate, ClienteResponse, ClienteUpdate
from app.schemas.equipo import EmpleadoCreate, EmpleadoResponse

router = APIRouter()


def mapear_cliente_a_response(c: ClienteAutonomo) -> ClienteResponse:
    activo = c.usuario.activo if c.usuario else True
    return ClienteResponse(
        id=c.id,
        usuarioId=c.usuario_id,
        asesoriaId=c.asesoria_id,
        nif=c.nif,
        nombreFiscal=c.nombre_fiscal,
        actividadIae=c.actividad_iae,
        telefono=c.telefono,
        domicilioFiscal=c.domicilio_fiscal,
        activo=activo,
        fechaAlta=c.fecha_alta.isoformat() if c.fecha_alta else "",
    )


@router.get("/clientes", response_model=List[ClienteResponse])
def listar_clientes(
    asesoria_id: Optional[str] = Query(None, description="Filtrar por asesoría"),
    activo: Optional[bool] = Query(None, description="Filtrar por activos o pausados"),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(obtener_usuario_actual),
):
    """Obtiene la cartera de autónomos gestionados por la asesoría."""
    query = RepositorioClientes(db, usuario).consulta()
    if asesoria_id:
        query = query.filter(ClienteAutonomo.asesoria_id == asesoria_id)
    if activo is not None:
        query = query.join(Usuario, ClienteAutonomo.usuario_id == Usuario.id).filter(Usuario.activo == activo)

    clientes = query.all()
    return [mapear_cliente_a_response(c) for c in clientes]


@router.get("/clientes/{cliente_id}", response_model=ClienteResponse)
def obtener_cliente(cliente_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(obtener_usuario_actual)):
    """Obtiene el detalle de un cliente autónomo."""
    cliente = RepositorioClientes(db, usuario).obtener(cliente_id)
    return mapear_cliente_a_response(cliente)


@router.post("/clientes", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
def crear_cliente(
    cliente_in: ClienteCreate,
    db: Session = Depends(get_db),
    gestor: Usuario = Depends(solo_gestor),
):
    """Registra un nuevo autónomo en la cartera de la asesoría."""
    asesoria_propia(db, gestor, cliente_in.asesoriaId)
    titular = db.get(Usuario, cliente_in.usuarioId)
    if not titular or titular.asesoria_id != gestor.asesoria_id:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    existente = db.query(ClienteAutonomo).filter(ClienteAutonomo.nif == cliente_in.nif).first()
    if existente:
        raise HTTPException(status_code=400, detail="Ya existe un autónomo con este NIF")

    nuevo_cliente = ClienteAutonomo(
        usuario_id=cliente_in.usuarioId,
        asesoria_id=cliente_in.asesoriaId,
        nif=cliente_in.nif,
        nombre_fiscal=cliente_in.nombreFiscal,
        actividad_iae=cliente_in.actividadIae,
        telefono=cliente_in.telefono,
        domicilio_fiscal=cliente_in.domicilioFiscal,
    )
    db.add(nuevo_cliente)
    db.commit()
    db.refresh(nuevo_cliente)

    return mapear_cliente_a_response(nuevo_cliente)


@router.put("/clientes/{cliente_id}", response_model=ClienteResponse)
def actualizar_cliente(
    cliente_id: str,
    cliente_in: ClienteUpdate,
    db: Session = Depends(get_db),
    gestor: Usuario = Depends(solo_gestor),
):
    """Edita los datos del autónomo o pausa/reactiva su acceso."""
    cliente = RepositorioClientes(db, gestor).obtener(cliente_id)

    if cliente_in.nombreFiscal is not None:
        cliente.nombre_fiscal = cliente_in.nombreFiscal
    if cliente_in.actividadIae is not None:
        cliente.actividad_iae = cliente_in.actividadIae
    if cliente_in.telefono is not None:
        cliente.telefono = cliente_in.telefono
    if cliente_in.domicilioFiscal is not None:
        cliente.domicilio_fiscal = cliente_in.domicilioFiscal

    if cliente_in.activo is not None and cliente.usuario:
        cliente.usuario.activo = cliente_in.activo

    db.commit()
    db.refresh(cliente)
    return mapear_cliente_a_response(cliente)


@router.delete("/clientes/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_cliente(cliente_id: str, db: Session = Depends(get_db), gestor: Usuario = Depends(solo_gestor)):
    """Elimina al cliente autónomo, su usuario y los de sus empleados (baja definitiva)."""
    cliente = RepositorioClientes(db, gestor).obtener(cliente_id)

    usuario = cliente.usuario
    for empleado in list(cliente.empleados):
        db.delete(empleado.usuario)
    db.delete(cliente)
    if usuario:
        db.delete(usuario)
    db.commit()
    return None


def cliente_con_equipo(db: Session, usuario: Usuario, cliente_id: str) -> ClienteAutonomo:
    """Al equipo de un autónomo solo acceden él y su gestor, no sus empleados."""
    cliente = RepositorioClientes(db, usuario).obtener(cliente_id)
    if not usuario.es_gestor and cliente.usuario_id != usuario.id:
        raise HTTPException(status_code=403, detail="Solo el titular o su gestor pueden gestionar empleados")
    return cliente


def mapear_empleado(e: EmpleadoCliente) -> EmpleadoResponse:
    return EmpleadoResponse(usuarioId=e.usuario_id, nombre=e.usuario.nombre, email=e.usuario.email, puesto=e.puesto)


@router.get("/clientes/{cliente_id}/empleados", response_model=List[EmpleadoResponse])
def listar_empleados(cliente_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(obtener_usuario_actual)):
    return [mapear_empleado(e) for e in cliente_con_equipo(db, usuario, cliente_id).empleados]


@router.post("/clientes/{cliente_id}/empleados", response_model=EmpleadoResponse, status_code=status.HTTP_201_CREATED)
def crear_empleado(
    cliente_id: str,
    datos: EmpleadoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(obtener_usuario_actual),
):
    """Da de alta a una persona a cargo del autónomo, con su propio acceso."""
    cliente = cliente_con_equipo(db, usuario, cliente_id)
    if db.query(Usuario).filter(Usuario.email == datos.email.strip().lower()).first():
        raise HTTPException(status_code=400, detail="Ya existe una cuenta con este correo electrónico")
    empleado = EmpleadoCliente(
        usuario=Usuario(asesoria_id=cliente.asesoria_id, email=datos.email, nombre=datos.nombre.strip(),
                        password_hash=hash_password(datos.password), rol="AUTONOMO"),
        puesto=datos.puesto,
    )
    cliente.empleados.append(empleado)
    db.commit()
    db.refresh(empleado)
    return mapear_empleado(empleado)


@router.delete("/clientes/{cliente_id}/empleados/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_empleado(
    cliente_id: str,
    usuario_id: str,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(obtener_usuario_actual),
):
    cliente = cliente_con_equipo(db, usuario, cliente_id)
    empleado = next((e for e in cliente.empleados if e.usuario_id == usuario_id), None)
    if not empleado:
        raise HTTPException(status_code=404, detail="Empleado no encontrado")
    db.delete(empleado.usuario)
    db.commit()
