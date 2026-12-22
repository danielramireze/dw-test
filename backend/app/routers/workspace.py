import sqlite3

from fastapi import APIRouter, Depends

from ..auth import usuario_actual, workspace_de
from ..db import db

router = APIRouter(tags=["workspace"])


@router.get("/workspace")
def ver_workspace(
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Cabecera del workspace del dueño con su métrica principal."""
    ws = workspace_de(conn, usuario)
    abiertos = conn.execute(
        "SELECT COUNT(*) FROM espacios WHERE workspace_id = ? AND estatus = 'abierto'",
        (ws["id"],),
    ).fetchone()[0]
    return {
        "id": ws["id"],
        "nombre": ws["nombre"],
        "dueno": {"id": usuario["id"], "nombre": usuario["nombre"], "empresa": usuario["empresa"]},
        "espacios_abiertos": abiertos,
    }
