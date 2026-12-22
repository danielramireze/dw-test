from conftest import como

from app.db import get_conn


def test_sin_header_regresa_401(client):
    resp = client.get("/api/workspace")
    assert resp.status_code == 401


def test_cliente_no_ve_workspace(client):
    resp = client.get("/api/workspace", headers=como("u-marta"))
    assert resp.status_code == 403


def test_dueno_ve_su_workspace(client):
    resp = client.get("/api/workspace", headers=como("u-laura"))
    assert resp.status_code == 200
    datos = resp.json()
    assert datos["id"] == "ws-pepsi"
    assert datos["nombre"] == "Pepsi México"


def test_metrica_espacios_abiertos(client):
    # Pepsi tiene 4 espacios abiertos y 3 cerrados en los datos de ejemplo: la métrica cuenta solo los abiertos.
    resp = client.get("/api/workspace", headers=como("u-laura"))
    assert resp.status_code == 200
    datos = resp.json()
    assert datos["espacios_abiertos"] == 4


def test_metrica_de_cada_dueno_cuenta_solo_sus_abiertos(client):
    conn = get_conn()
    try:
        workspaces = conn.execute("SELECT id, dueno_id FROM workspaces").fetchall()
        espacios = conn.execute("SELECT workspace_id, estatus FROM espacios").fetchall()
    finally:
        conn.close()
    assert any(e["estatus"] == "cerrado" for e in espacios), "los datos de ejemplo deben traer espacios cerrados"

    for ws in workspaces:
        abiertos = sum(1 for e in espacios if e["workspace_id"] == ws["id"] and e["estatus"] == "abierto")
        resp = client.get("/api/workspace", headers=como(ws["dueno_id"]))
        assert resp.status_code == 200
        assert resp.json()["espacios_abiertos"] == abiertos, f"métrica de {ws['dueno_id']}"


def test_metrica_coincide_con_la_lista_de_abiertos(client):
    metrica = client.get("/api/workspace", headers=como("u-laura")).json()["espacios_abiertos"]
    lista = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()
    assert metrica == len(lista)


def test_metrica_sube_al_abrir_un_espacio(client):
    antes = client.get("/api/workspace", headers=como("u-laura")).json()["espacios_abiertos"]
    creado = client.post(
        "/api/espacios",
        json={"nombre": "Nuevo", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )
    assert creado.status_code == 201

    despues = client.get("/api/workspace", headers=como("u-laura")).json()["espacios_abiertos"]
    assert despues == antes + 1
    # Abrir un espacio en Pepsi no cambia la métrica de Grupo Modelo.
    assert client.get("/api/workspace", headers=como("u-diego")).json()["espacios_abiertos"] == 2
