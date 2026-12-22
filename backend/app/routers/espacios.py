import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints

from ..auth import usuario_actual, workspace_de
from ..db import db

router = APIRouter(tags=["espacios"])

Estatus = Literal["abierto", "cerrado"]


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _resumen(fila: sqlite3.Row) -> dict:
    return {
        "id": fila["id"],
        "nombre": fila["nombre"],
        "estatus": fila["estatus"],
        "reporte_id": fila["reporte_id"],
        "creado_en": fila["creado_en"],
        "cerrado_en": fila["cerrado_en"],
    }


def _espacios_visibles(conn: sqlite3.Connection, usuario: sqlite3.Row, estatus: Estatus) -> list[sqlite3.Row]:
    """El dueño ve los espacios de su workspace; el cliente, los espacios donde fue invitado."""
    # Los abiertos se ordenan por fecha de creación y los cerrados por fecha de cierre; el más reciente primero.
    # Las fechas no guardan fracciones de segundo: si empatan, va primero el espacio creado al último (rowid mayor).
    orden = "e.cerrado_en" if estatus == "cerrado" else "e.creado_en"
    if usuario["tipo"] == "dueno":
        ws = workspace_de(conn, usuario)
        return conn.execute(
            f"""
            SELECT e.* FROM espacios e
            WHERE e.workspace_id = ? AND e.estatus = ?
            ORDER BY {orden} DESC, e.rowid DESC
            """,
            (ws["id"], estatus),
        ).fetchall()
    return conn.execute(
        f"""
        SELECT e.* FROM espacios e
        JOIN espacio_invitados ei ON (ei.espacio_id = e.id AND ei.usuario_id = ?)
        WHERE e.estatus = ?
        ORDER BY {orden} DESC, e.rowid DESC
        """,
        (usuario["id"], estatus),
    ).fetchall()


def _puede_ver(conn: sqlite3.Connection, usuario: sqlite3.Row, espacio: sqlite3.Row) -> bool:
    if usuario["tipo"] == "dueno":
        ws = conn.execute("SELECT id FROM workspaces WHERE dueno_id = ?", (usuario["id"],)).fetchone()
        return ws is not None and ws["id"] == espacio["workspace_id"]
    invitado = conn.execute(
        "SELECT 1 FROM espacio_invitados WHERE espacio_id = ? AND usuario_id = ?",
        (espacio["id"], usuario["id"]),
    ).fetchone()
    return invitado is not None


def _espacio_o_404(conn: sqlite3.Connection, espacio_id: str) -> sqlite3.Row:
    espacio = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    if espacio is None:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    return espacio


def espacio_del_participante(
    espacio_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
) -> sqlite3.Row:
    """Dependencia de lo que pueden hacer los participantes (el dueño del workspace y los invitados):
    entrega el espacio, o responde 404 si no existe y 403 si el usuario no participa en él."""
    espacio = _espacio_o_404(conn, espacio_id)
    if not _puede_ver(conn, usuario, espacio):
        raise HTTPException(status_code=403, detail="No tienes acceso a este espacio")
    return espacio


def _espacio_del_dueno(
    espacio_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
) -> sqlite3.Row:
    """Dependencia de las acciones del dueño: entrega el espacio, o responde 404 si no existe y 403 si el
    usuario no es el dueño de su workspace.

    Al ser una dependencia se resuelve antes de validar el cuerpo de la petición, así que quien no tiene
    permiso recibe 403 aunque mande datos inválidos. La excepción es un cuerpo que no es JSON válido:
    FastAPI lo rechaza con 422 al leerlo, antes de resolver las dependencias.
    """
    espacio = _espacio_o_404(conn, espacio_id)
    es_dueno = conn.execute(
        "SELECT 1 FROM workspaces WHERE id = ? AND dueno_id = ?",
        (espacio["workspace_id"], usuario["id"]),
    ).fetchone()
    if es_dueno is None:
        raise HTTPException(status_code=403, detail="Solo el dueño del workspace puede modificar este espacio")
    return espacio


def _exigir_abierto(espacio: sqlite3.Row) -> None:
    """Los invitados de un espacio cerrado ya no se pueden cambiar."""
    if espacio["estatus"] != "abierto":
        raise HTTPException(status_code=409, detail="El espacio está cerrado")


def _detalle(conn: sqlite3.Connection, espacio: sqlite3.Row) -> dict:
    """Forma de respuesta de un espacio con su dueño, su reporte y sus invitados."""
    reporte = conn.execute(
        "SELECT id, titulo FROM reportes WHERE id = ?", (espacio["reporte_id"],)
    ).fetchone()
    invitados = conn.execute(
        """
        SELECT u.id, u.nombre, u.empresa, ei.invitado_en
        FROM espacio_invitados ei JOIN usuarios u ON u.id = ei.usuario_id
        WHERE ei.espacio_id = ?
        ORDER BY ei.invitado_en
        """,
        (espacio["id"],),
    ).fetchall()
    dueno = conn.execute(
        "SELECT u.id, u.nombre, u.empresa FROM workspaces w JOIN usuarios u ON u.id = w.dueno_id "
        "WHERE w.id = ?",
        (espacio["workspace_id"],),
    ).fetchone()
    return {
        **_resumen(espacio),
        "workspace_id": espacio["workspace_id"],
        "dueno": dict(dueno),
        "reporte": dict(reporte) if reporte else None,
        "invitados": [dict(i) for i in invitados],
    }


def _validar_invitables(conn: sqlite3.Connection, usuario_ids: list[str]) -> dict[str, sqlite3.Row]:
    """Comprueba con una sola consulta que todos existan (404 si no) y sean clientes (422 si no).

    Regresa los usuarios validados, por id.
    """
    if not usuario_ids:
        return {}
    marcadores = ", ".join("?" * len(usuario_ids))
    filas = conn.execute(
        f"SELECT id, nombre, empresa, tipo FROM usuarios WHERE id IN ({marcadores})", usuario_ids
    ).fetchall()
    usuarios = {f["id"]: f for f in filas}
    tipo_de = {f["id"]: f["tipo"] for f in filas}

    inexistentes = [u for u in usuario_ids if u not in tipo_de]
    if inexistentes:
        raise HTTPException(status_code=404, detail=f"Usuario no encontrado: {', '.join(inexistentes)}")
    no_clientes = [u for u in usuario_ids if tipo_de[u] != "cliente"]
    if no_clientes:
        raise HTTPException(status_code=422, detail=f"Solo se puede invitar a clientes: {', '.join(no_clientes)}")
    return usuarios


@router.get("/espacios")
def listar_espacios(
    estatus: Estatus = Query(default="abierto"),
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    filas = _espacios_visibles(conn, usuario, estatus)
    return [_resumen(f) for f in filas]


class NuevoEspacio(BaseModel):
    # Los espacios de los extremos se recortan antes de validar la longitud: así un nombre formado
    # solo por espacios se rechaza con 422 en lugar de guardarse vacío.
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    reporte_id: str
    invitados: list[str] = Field(default_factory=list)


@router.post("/espacios", status_code=201)
def crear_espacio(
    datos: NuevoEspacio,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Abre un espacio nuevo en el workspace del dueño y deja invitados a los clientes indicados."""
    ws = workspace_de(conn, usuario)

    reporte = conn.execute(
        "SELECT * FROM reportes WHERE id = ? AND workspace_id = ?", 
        (datos.reporte_id, ws["id"])
    ).fetchone()
    
    if reporte is None:
        raise HTTPException(status_code=422, detail="Reporte no encontrado en tu workspace")

    # Se valida a todos los invitados antes de guardar, para que un invitado inválido no deje nada creado.
    invitados = list(dict.fromkeys(datos.invitados))  # sin repetidos, en el orden recibido
    _validar_invitables(conn, invitados)

    espacio_id = f"esp-{uuid.uuid4().hex[:8]}"
    creado = ahora()
    conn.execute(
        "INSERT INTO espacios (id, workspace_id, reporte_id, nombre, estatus, creado_en, cerrado_en) "
        "VALUES (?, ?, ?, ?, 'abierto', ?, NULL)",
        (espacio_id, ws["id"], datos.reporte_id, datos.nombre, creado),
    )
    conn.executemany(
        "INSERT INTO espacio_invitados (espacio_id, usuario_id, invitado_en) VALUES (?, ?, ?)",
        [(espacio_id, usuario_id, creado) for usuario_id in invitados],
    )
    conn.commit()
    fila = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    return _resumen(fila)


@router.get("/espacios/{espacio_id}")
def ver_espacio(
    espacio: sqlite3.Row = Depends(espacio_del_participante),
    conn: sqlite3.Connection = Depends(db),
):
    return _detalle(conn, espacio)


@router.post("/espacios/{espacio_id}/cerrar")
def cerrar_espacio(
    espacio: sqlite3.Row = Depends(_espacio_del_dueno),
    conn: sqlite3.Connection = Depends(db),
):
    """Cierra un espacio abierto. Solo lo puede hacer el dueño del workspace."""
    # La condición de estatus va en el mismo UPDATE: si el espacio ya estaba cerrado no se toca
    # ninguna fila y la fecha de cierre original se conserva, aunque lleguen dos peticiones a la vez.
    cambio = conn.execute(
        "UPDATE espacios SET estatus = 'cerrado', cerrado_en = ? WHERE id = ? AND estatus = 'abierto'",
        (ahora(), espacio["id"]),
    )
    if cambio.rowcount == 0:
        raise HTTPException(status_code=409, detail="El espacio ya está cerrado")
    conn.commit()
    return _detalle(conn, _espacio_o_404(conn, espacio["id"]))


@router.get("/espacios/{espacio_id}/invitables")
def listar_invitables(
    espacio: sqlite3.Row = Depends(_espacio_del_dueno),
    conn: sqlite3.Connection = Depends(db),
):
    """Clientes que todavía no están invitados al espacio, para el selector "Invitar cliente"."""
    filas = conn.execute(
        """
        SELECT u.id, u.nombre, u.empresa FROM usuarios u
        WHERE u.tipo = 'cliente'
          AND NOT EXISTS (
              SELECT 1 FROM espacio_invitados ei
              WHERE ei.espacio_id = ? AND ei.usuario_id = u.id
          )
        ORDER BY u.nombre
        """,
        (espacio["id"],),
    ).fetchall()
    return [dict(f) for f in filas]


class NuevoInvitado(BaseModel):
    usuario_id: str


@router.post("/espacios/{espacio_id}/invitados", status_code=201)
def invitar_cliente(
    datos: NuevoInvitado,
    espacio: sqlite3.Row = Depends(_espacio_del_dueno),
    conn: sqlite3.Connection = Depends(db),
):
    """Invita a un cliente a un espacio abierto. Solo lo puede hacer el dueño del workspace."""
    _exigir_abierto(espacio)
    cliente = _validar_invitables(conn, [datos.usuario_id])[datos.usuario_id]

    # La llave primaria (espacio_id, usuario_id) impide la invitación repetida: si ya existe,
    # OR IGNORE no inserta nada y se responde 409 sin haber consultado antes.
    invitado_en = ahora()
    alta = conn.execute(
        "INSERT OR IGNORE INTO espacio_invitados (espacio_id, usuario_id, invitado_en) VALUES (?, ?, ?)",
        (espacio["id"], cliente["id"], invitado_en),
    )
    if alta.rowcount == 0:
        raise HTTPException(status_code=409, detail="El cliente ya está invitado a este espacio")
    conn.commit()
    return {
        "id": cliente["id"],
        "nombre": cliente["nombre"],
        "empresa": cliente["empresa"],
        "invitado_en": invitado_en,
    }


@router.delete("/espacios/{espacio_id}/invitados/{usuario_id}", status_code=204)
def quitar_cliente(
    usuario_id: str,
    espacio: sqlite3.Row = Depends(_espacio_del_dueno),
    conn: sqlite3.Connection = Depends(db),
):
    """Quita a un cliente de un espacio abierto. Solo lo puede hacer el dueño del workspace.

    Los permisos del cliente se leen de esta tabla en cada petición, así que al borrar la fila deja de
    ver el espacio, su reporte y sus mensajes desde su siguiente petición.
    """
    _exigir_abierto(espacio)
    baja = conn.execute(
        "DELETE FROM espacio_invitados WHERE espacio_id = ? AND usuario_id = ?",
        (espacio["id"], usuario_id),
    )
    if baja.rowcount == 0:
        raise HTTPException(status_code=404, detail="El cliente no está invitado a este espacio")
    conn.commit()
