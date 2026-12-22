import sqlite3

import pytest

from app.db import get_conn


def test_los_datos_de_ejemplo_no_tienen_referencias_rotas(client):
    conn = get_conn()
    try:
        rotas = conn.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        conn.close()
    assert rotas == []


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO espacio_invitados SELECT id, 'u-no-existe', '2024-01-01T00:00:00Z' FROM espacios LIMIT 1",
        "INSERT INTO espacio_invitados SELECT 'esp-no-existe', id, '2024-01-01T00:00:00Z' FROM usuarios LIMIT 1",
        "INSERT INTO mensajes SELECT 'msg-x', 'esp-no-existe', id, 'hola', '2024-01-01T00:00:00Z' FROM usuarios LIMIT 1",
        "INSERT INTO mensajes SELECT 'msg-x', id, 'u-no-existe', 'hola', '2024-01-01T00:00:00Z' FROM espacios LIMIT 1",
        "INSERT INTO espacios SELECT 'esp-x', 'ws-no-existe', id, 'x', 'abierto', '2024-01-01T00:00:00Z', NULL "
        "FROM reportes LIMIT 1",
        "INSERT INTO espacios SELECT 'esp-x', workspace_id, 'rep-no-existe', 'x', 'abierto', '2024-01-01T00:00:00Z', NULL "
        "FROM reportes LIMIT 1",
    ],
    ids=[
        "invitacion-sin-usuario",
        "invitacion-sin-espacio",
        "mensaje-sin-espacio",
        "mensaje-sin-autor",
        "espacio-sin-workspace",
        "espacio-sin-reporte",
    ],
)
def test_la_base_rechaza_una_fila_que_apunta_a_algo_que_no_existe(client, sql):
    # La API ya valida antes de guardar; esto comprueba la segunda barrera, la de la propia base.
    conn = get_conn()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    finally:
        conn.close()


def test_las_invitaciones_tienen_un_indice_por_usuario(client):
    # La lista de espacios de un cliente busca sus invitaciones por usuario_id.
    conn = get_conn()
    try:
        indices = [f["name"] for f in conn.execute("PRAGMA index_list(espacio_invitados)")]
        primeras_columnas = {conn.execute(f"PRAGMA index_info({nombre})").fetchone()["name"] for nombre in indices}
    finally:
        conn.close()
    assert "usuario_id" in primeras_columnas
