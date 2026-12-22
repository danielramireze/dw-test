import pytest
from conftest import como

from app.db import get_conn


def test_dueno_lista_sus_abiertos(client):
    resp = client.get("/api/espacios?estatus=abierto", headers=como("u-laura"))
    assert resp.status_code == 200
    ids = {e["id"] for e in resp.json()}
    assert ids == {"esp-001", "esp-002", "esp-003", "esp-004"}


def test_dueno_lista_sus_cerrados(client):
    resp = client.get("/api/espacios?estatus=cerrado", headers=como("u-laura"))
    assert resp.status_code == 200
    ids = {e["id"] for e in resp.json()}
    assert ids == {"esp-005", "esp-006", "esp-007"}


def _espacios_por_cliente(estatus: str) -> dict[str, set[str]]:
    """Lee directo de la base, sin pasar por la API, a qué espacios está invitado cada cliente."""
    conn = get_conn()
    try:
        clientes = [f["id"] for f in conn.execute("SELECT id FROM usuarios WHERE tipo = 'cliente'")]
        con_estatus = {f["id"] for f in conn.execute("SELECT id FROM espacios WHERE estatus = ?", (estatus,))}
        invitaciones = conn.execute("SELECT usuario_id, espacio_id FROM espacio_invitados").fetchall()
    finally:
        conn.close()
    return {
        cliente: {i["espacio_id"] for i in invitaciones if i["usuario_id"] == cliente} & con_estatus
        for cliente in clientes
    }


@pytest.mark.parametrize("estatus", ["abierto", "cerrado"])
def test_cada_cliente_lista_solo_donde_esta_invitado(client, estatus):
    esperado = _espacios_por_cliente(estatus)
    assert any(esperado.values()), "los datos de ejemplo deben traer clientes con invitaciones"

    for cliente, espacios in esperado.items():
        resp = client.get(f"/api/espacios?estatus={estatus}", headers=como(cliente))
        assert resp.status_code == 200
        assert {e["id"] for e in resp.json()} == espacios, f"lista de {cliente}"


def test_cliente_sin_invitaciones_no_lista_espacios(client):
    for estatus in ("abierto", "cerrado"):
        resp = client.get(f"/api/espacios?estatus={estatus}", headers=como("u-ruben"))
        assert resp.status_code == 200
        assert resp.json() == []


def test_espacio_nuevo_solo_lo_lista_su_invitado(client):
    creado = client.post(
        "/api/espacios",
        json={"nombre": "Solo para Marta", "reporte_id": "rep-001", "invitados": ["u-marta"]},
        headers=como("u-laura"),
    )
    assert creado.status_code == 201
    espacio_id = creado.json()["id"]

    de_marta = client.get("/api/espacios?estatus=abierto", headers=como("u-marta"))
    assert espacio_id in {e["id"] for e in de_marta.json()}

    de_ruben = client.get("/api/espacios?estatus=abierto", headers=como("u-ruben"))
    assert espacio_id not in {e["id"] for e in de_ruben.json()}


def test_estatus_invalido_regresa_422(client):
    resp = client.get("/api/espacios?estatus=pausado", headers=como("u-laura"))
    assert resp.status_code == 422


def test_dueno_abre_espacio(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Sabritas Q3", "reporte_id": "rep-001", "invitados": ["u-marta"]},
        headers=como("u-laura"),
    )
    assert resp.status_code == 201
    datos = resp.json()
    assert datos["estatus"] == "abierto"
    assert datos["nombre"] == "Sabritas Q3"

    detalle = client.get(f"/api/espacios/{datos['id']}", headers=como("u-laura"))
    assert detalle.status_code == 200
    assert [i["id"] for i in detalle.json()["invitados"]] == ["u-marta"]


def test_cliente_no_puede_abrir_espacio(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Intento", "reporte_id": "rep-001"},
        headers=como("u-marta"),
    )
    assert resp.status_code == 403


def test_nombre_vacio_regresa_422(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )
    assert resp.status_code == 422


def test_invitado_ve_detalle(client):
    resp = client.get("/api/espacios/esp-001", headers=como("u-marta"))
    assert resp.status_code == 200
    assert resp.json()["reporte"]["id"] == "rep-001"


def test_no_invitado_no_ve_detalle(client):
    resp = client.get("/api/espacios/esp-001", headers=como("u-ruben"))
    assert resp.status_code == 403


def test_espacio_inexistente_regresa_404(client):
    resp = client.get("/api/espacios/esp-nope", headers=como("u-laura"))
    assert resp.status_code == 404
