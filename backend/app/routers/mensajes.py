import sqlite3
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints

from ..auth import usuario_actual
from ..db import db
from .espacios import ahora, espacio_del_participante

router = APIRouter(tags=["mensajes"])

# Las reglas no fijan un máximo. Se pone uno amplio para que un solo mensaje no pueda ocupar megas.
LONGITUD_MAXIMA = 4000


@router.get("/espacios/{espacio_id}/mensajes")
def listar_mensajes(
    espacio: sqlite3.Row = Depends(espacio_del_participante),
    conn: sqlite3.Connection = Depends(db),
):
    """Mensajes del espacio, del más antiguo al más reciente. Solo para sus participantes."""
    # El autor se toma de la tabla de usuarios y no de la de invitados: los mensajes de un cliente
    # al que después quitaron del espacio se siguen listando con su nombre.
    # rowid desempata los mensajes enviados en el mismo segundo, en el orden en que se guardaron.
    filas = conn.execute(
        """
        SELECT m.id, m.texto, m.enviado_en, u.id AS autor_id, u.nombre AS autor_nombre, u.empresa AS autor_empresa
        FROM mensajes m JOIN usuarios u ON u.id = m.autor_id
        WHERE m.espacio_id = ?
        ORDER BY m.enviado_en, m.rowid
        """,
        (espacio["id"],),
    ).fetchall()
    return [
        {
            "id": f["id"],
            "texto": f["texto"],
            "enviado_en": f["enviado_en"],
            "autor": {"id": f["autor_id"], "nombre": f["autor_nombre"], "empresa": f["autor_empresa"]},
        }
        for f in filas
    ]


class NuevoMensaje(BaseModel):
    # Se recortan los espacios de los extremos antes de validar: un texto vacío o formado solo por
    # espacios se rechaza con 422.
    texto: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LONGITUD_MAXIMA)]


@router.post("/espacios/{espacio_id}/mensajes", status_code=201)
def enviar_mensaje(
    datos: NuevoMensaje,
    espacio: sqlite3.Row = Depends(espacio_del_participante),
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Guarda un mensaje del usuario en sesión en un espacio abierto. Solo para sus participantes."""
    if espacio["estatus"] != "abierto":
        raise HTTPException(status_code=409, detail="El espacio está cerrado; ya no se pueden enviar mensajes")

    # El autor es siempre el usuario del header: el cuerpo solo acepta el texto.
    mensaje_id = f"msg-{uuid.uuid4().hex}"
    enviado_en = ahora()
    conn.execute(
        "INSERT INTO mensajes (id, espacio_id, autor_id, texto, enviado_en) VALUES (?, ?, ?, ?, ?)",
        (mensaje_id, espacio["id"], usuario["id"], datos.texto, enviado_en),
    )
    conn.commit()
    return {
        "id": mensaje_id,
        "texto": datos.texto,
        "enviado_en": enviado_en,
        "autor": {"id": usuario["id"], "nombre": usuario["nombre"], "empresa": usuario["empresa"]},
    }
