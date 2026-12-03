"""Patrón Repository: el acceso a datos pasa por aquí y ya sale filtrado según quién pregunta (RNF-03)."""
from fastapi import HTTPException
from sqlalchemy import extract, false
from sqlalchemy.orm import Session

from app.models.entities import Asesoria, ClienteAutonomo, ExportacionContable, Gasto, Usuario


class Repositorio:
    modelo = None
    no_encontrado = "No encontrado"

    def __init__(self, db: Session, usuario: Usuario):
        self.db = db
        self.usuario = usuario

    def consulta(self):
        return self.db.query(self.modelo).filter(self.modelo.asesoria_id == self.usuario.asesoria_id)

    def obtener(self, identificador: str):
        """Lo ajeno responde igual que lo inexistente, para no revelar que existe."""
        encontrado = self.consulta().filter(self.modelo.id == identificador).first()
        if not encontrado:
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        return encontrado


class RepositorioClientes(Repositorio):
    modelo = ClienteAutonomo
    no_encontrado = "Cliente no encontrado"

    def consulta(self):
        consulta = super().consulta()
        if self.usuario.es_gestor:
            return consulta
        titular = self.usuario.cliente_titular_id
        return consulta.filter(ClienteAutonomo.id == titular if titular else false())


class RepositorioGastos(Repositorio):
    modelo = Gasto
    no_encontrado = "Gasto no encontrado"

    def consulta(self):
        consulta = super().consulta()
        if self.usuario.es_gestor:
            return consulta
        titular = self.usuario.cliente_titular_id
        return consulta.filter(Gasto.cliente_id == titular if titular else false())

    def exportables(self, anio: int, meses: list[int], cliente_id: str | None = None):
        """Solo los gastos en verde: deducibles sin incidencias o aprobados por el gestor."""
        consulta = self.consulta().filter(
            extract("year", Gasto.fecha_emision) == anio,
            extract("month", Gasto.fecha_emision).in_(meses),
            Gasto.estado_semaforo == "verde",
        )
        if cliente_id:
            consulta = consulta.filter(Gasto.cliente_id == cliente_id)
        return consulta.order_by(Gasto.fecha_emision.asc()).all()


class RepositorioExportaciones(Repositorio):
    modelo = ExportacionContable
    no_encontrado = "Lote de exportación no encontrado"


def asesoria_propia(db: Session, usuario: Usuario, cif: str) -> Asesoria:
    if cif.upper() != usuario.asesoria_id:
        raise HTTPException(status_code=404, detail="Asesoría no encontrada")
    return db.get(Asesoria, usuario.asesoria_id)
