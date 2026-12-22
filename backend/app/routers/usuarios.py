import sqlite3

from fastapi import APIRouter, Depends

from ..auth import usuario_actual
from ..db import db

router = APIRouter(tags=["usuarios"])


@router.get("/usuarios")
def listar_usuarios(conn: sqlite3.Connection = Depends(db)):
    """Lista de usuarios para el login simulado."""
    filas = conn.execute(
        "SELECT id, nombre, email, empresa, tipo FROM usuarios ORDER BY tipo, nombre"
    ).fetchall()
    return [dict(f) for f in filas]


@router.get("/me")
def yo(usuario: sqlite3.Row = Depends(usuario_actual)):
    return dict(usuario)
