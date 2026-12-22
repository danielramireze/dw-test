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


@router.get("/reportes/{reporte_id}/html")
def ver_reporte_html(
    reporte_id: str,
    usuario_id: str = Query(..., description="Usuario que consulta el reporte"),
    conn: sqlite3.Connection = Depends(db),
):
    """Entrega el HTML del reporte para embeberlo en la pantalla del espacio.

    Se recibe el usuario por query string porque el iframe no puede mandar headers.
    """
    reporte = conn.execute("SELECT * FROM reportes WHERE id = ?", (reporte_id,)).fetchone()
    if reporte is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    archivo = CARPETA_REPORTES / reporte["archivo"]
    if not archivo.exists():
        raise HTTPException(status_code=404, detail="Archivo del reporte no disponible")
    return FileResponse(archivo, media_type="text/html")
