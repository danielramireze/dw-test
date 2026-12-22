import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from ..auth import usuario_actual, workspace_de
from ..db import db

router = APIRouter(tags=["reportes"])

CARPETA_REPORTES = Path(__file__).resolve().parent.parent.parent / "reportes"


@router.get("/reportes")
def listar_reportes(
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Reportes disponibles en el workspace del dueño (para abrir un espacio)."""
    ws = workspace_de(conn, usuario)
    filas = conn.execute(
        "SELECT id, titulo FROM reportes WHERE workspace_id = ? ORDER BY titulo", (ws["id"],)
    ).fetchall()
    return [dict(f) for f in filas]


def _puede_ver_reporte(conn: sqlite3.Connection, usuario: sqlite3.Row, reporte: sqlite3.Row) -> bool:
    """El dueño ve los reportes de su workspace; el cliente, los de espacios donde está invitado."""
    if usuario["tipo"] == "dueno":
        ws = conn.execute(
            "SELECT 1 FROM workspaces WHERE id = ? AND dueno_id = ?",
            (reporte["workspace_id"], usuario["id"]),
        ).fetchone()
        return ws is not None
    invitado = conn.execute(
        """
        SELECT 1 FROM espacios e
        JOIN espacio_invitados ei ON (ei.espacio_id = e.id AND ei.usuario_id = ?)
        WHERE e.reporte_id = ? AND e.workspace_id = ?
        LIMIT 1
        """,
        (usuario["id"], reporte["id"], reporte["workspace_id"]),
    ).fetchone()
    return invitado is not None


@router.get("/reportes/{reporte_id}/html")
def ver_reporte_html(
    reporte_id: str,
    usuario_id: str | None = Query(default=None, description="Usuario que consulta el reporte"),
    conn: sqlite3.Connection = Depends(db),
):
    """Entrega el HTML del reporte para embeberlo en la pantalla del espacio.

    Se recibe el usuario por query string porque el iframe no puede mandar headers.
    """
    usuario = None
    if usuario_id:
        usuario = conn.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    if usuario is None:
        raise HTTPException(status_code=401, detail="Usuario no reconocido")

    reporte = conn.execute("SELECT * FROM reportes WHERE id = ?", (reporte_id,)).fetchone()
    if reporte is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    if not _puede_ver_reporte(conn, usuario, reporte):
        raise HTTPException(status_code=403, detail="No tienes acceso a este reporte")

    archivo = CARPETA_REPORTES / reporte["archivo"]
    if not archivo.exists():
        raise HTTPException(status_code=404, detail="Archivo del reporte no disponible")
    return FileResponse(archivo, media_type="text/html")