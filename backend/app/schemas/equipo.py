from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.auth import PATRON_EMAIL


class TelefonoDatos(BaseModel):
    numero: str = Field(..., pattern=r"^\+?[0-9 ]{9,20}$")
    descripcion: Optional[str] = Field(None, max_length=40)


class EmpleadoCreate(BaseModel):
    nombre: str = Field(..., min_length=2)
    email: str = Field(..., pattern=PATRON_EMAIL)
    password: str = Field(..., min_length=8)
    puesto: Optional[str] = Field(None, max_length=60)


class EmpleadoResponse(BaseModel):
    usuarioId: str
    nombre: str
    email: str
    puesto: Optional[str] = None
