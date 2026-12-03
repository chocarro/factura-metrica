from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencias import solo_gestor
from app.db.session import get_db
from app.models.entities import ExportacionContable, Usuario
from app.repositories import RepositorioExportaciones, RepositorioGastos, asesoria_propia
from app.schemas.exportacion import (
    ExportacionCreate,
    ExportacionDetalleResponse,
    ExportacionResponse,
)
from app.services.exportacion_engine import convertir_gastos_a_asientos, crear_generador

router = APIRouter()

MESES_TRIMESTRE = {
    1: [1, 2, 3],
    2: [4, 5, 6],
    3: [7, 8, 9],
    4: [10, 11, 12],
}


@router.post("/exportaciones", response_model=ExportacionDetalleResponse, status_code=status.HTTP_201_CREATED)
def crear_exportacion(
    exp_in: ExportacionCreate,
    db: Session = Depends(get_db),
    gestor: Usuario = Depends(solo_gestor),
):
    """Genera un nuevo lote de exportación contable (RF-11 / CU-08) para el trimestre especificado."""
    asesoria = asesoria_propia(db, gestor, exp_in.asesoriaId)

    meses = MESES_TRIMESTRE.get(exp_in.trimestre)
    if not meses:
        raise HTTPException(status_code=400, detail="Trimestre inválido (debe ser de 1 a 4)")

    gastos = RepositorioGastos(db, gestor).exportables(exp_in.anio, meses, exp_in.clienteId)

    asientos = convertir_gastos_a_asientos(gastos)
    total_importe = sum(a.total for a in asientos)

    # Persistir en la base de datos el registro del lote
    nueva_exp = ExportacionContable(
        asesoria_id=asesoria.cif,
        gestor_id=gestor.id,
        cliente_id=exp_in.clienteId,
        inicio_periodo=date(exp_in.anio, meses[0], 1),
        formato=exp_in.formato.value,
        num_asientos=len(asientos),
        total_importe=round(total_importe, 2),
    )
    db.add(nueva_exp)
    db.flush()
    for gasto in gastos:
        gasto.exportacion_id = nueva_exp.id
        gasto.estado = "EXPORTADO_CONTABILIZADO"
    db.commit()
    db.refresh(nueva_exp)

    metadatos = {
        "exportacionId": nueva_exp.id,
        "asesoriaCif": asesoria.cif,
        "asesoriaRazonSocial": asesoria.razon_social,
        "trimestre": f"{exp_in.trimestre}T",
        "anio": exp_in.anio,
        "numAsientos": len(asientos),
        "totalImporte": round(total_importe, 2),
        "fechaGeneracion": nueva_exp.created_at.isoformat() if nueva_exp.created_at else datetime.now().isoformat(),
    }

    contenido = crear_generador(exp_in.formato.value).generar(asientos, metadatos)

    return ExportacionDetalleResponse(
        id=nueva_exp.id,
        asesoriaId=nueva_exp.asesoria_id,
        trimestre=nueva_exp.trimestre,
        anio=nueva_exp.anio,
        formato=nueva_exp.formato,
        numAsientos=nueva_exp.num_asientos,
        totalImporte=nueva_exp.total_importe,
        createdAt=nueva_exp.created_at.isoformat() if nueva_exp.created_at else "",
        asientos=asientos,
        contenido=contenido,
    )


def resumen(lote: ExportacionContable) -> ExportacionResponse:
    return ExportacionResponse(
        id=lote.id,
        asesoriaId=lote.asesoria_id,
        trimestre=lote.trimestre,
        anio=lote.anio,
        formato=lote.formato,
        numAsientos=lote.num_asientos,
        totalImporte=lote.total_importe,
        createdAt=lote.created_at.isoformat() if lote.created_at else "",
    )


@router.get("/exportaciones", response_model=List[ExportacionResponse])
def listar_exportaciones(
    asesoria_id: Optional[str] = Query(None, description="Filtrar por asesoría"),
    db: Session = Depends(get_db),
    gestor: Usuario = Depends(solo_gestor),
):
    """Consulta el historial de lotes de exportación contable generados."""
    query = RepositorioExportaciones(db, gestor).consulta()
    if asesoria_id:
        query = query.filter(ExportacionContable.asesoria_id == asesoria_id)
    return [resumen(lote) for lote in query.order_by(ExportacionContable.created_at.desc()).all()]


@router.get("/exportaciones/{exportacion_id}", response_model=ExportacionResponse)
def obtener_exportacion(exportacion_id: str, db: Session = Depends(get_db), gestor: Usuario = Depends(solo_gestor)):
    """Obtiene el resumen de un lote de exportación."""
    return resumen(RepositorioExportaciones(db, gestor).obtener(exportacion_id))


@router.get("/exportaciones/{exportacion_id}/descargar")
def descargar_archivo_exportacion(
    exportacion_id: str,
    db: Session = Depends(get_db),
    gestor: Usuario = Depends(solo_gestor),
):
    """Descarga el fichero contable generado (.csv o .json) con los encabezados HTTP apropiados."""
    lote = RepositorioExportaciones(db, gestor).obtener(exportacion_id)
    gastos = RepositorioGastos(db, gestor).exportables(lote.anio, MESES_TRIMESTRE[lote.trimestre], lote.cliente_id)
    generador = crear_generador(lote.formato)
    contenido = generador.generar(
        convertir_gastos_a_asientos(gastos), {"loteId": lote.id, "trimestre": lote.trimestre, "anio": lote.anio})
    nombre_archivo = f"asientos_{lote.anio}_{lote.trimestre}T.{generador.extension}"
    return Response(
        content=contenido,
        media_type=generador.media_type,
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )
