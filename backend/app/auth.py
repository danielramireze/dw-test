"""Autenticación simulada.

No hay contraseñas. El front manda el id del usuario en el header X-User-Id
y el back confía en él. Esto es deliberado para la prueba: el foco está en
las reglas de negocio, no en el login.
"""
import sqlite3

from fastapi import Depends, Header, HTTPException

from .db import db


def usuario_actual(
    x_user_id: str | None = Header(default=None),
    conn: sqlite3.Connection = Depends(db),
) -> sqlite3.Row:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="Falta el header X-User-Id")
    usuario = conn.execute("SELECT * FROM usuarios WHERE id = ?", (x_user_id,)).fetchone()
    if usuario is None:
        raise HTTPException(status_code=401, detail="Usuario no reconocido")
    return usuario


def workspace_de(conn: sqlite3.Connection, usuario: sqlite3.Row) -> sqlite3.Row:
    """Regresa el workspace del dueño. Los clientes no tienen workspace."""
    if usuario["tipo"] != "dueno":
        raise HTTPException(status_code=403, detail="Solo el dueño puede ver el workspace")
    ws = conn.execute("SELECT * FROM workspaces WHERE dueno_id = ?", (usuario["id"],)).fetchone()
    if ws is None:
        raise HTTPException(status_code=404, detail="El usuario no tiene workspace")
    return ws
