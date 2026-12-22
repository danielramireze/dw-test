from conftest import como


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
    resp = client.get("/api/workspace", headers=como("u-laura"))
    assert resp.status_code == 200
    datos = resp.json()
    datos["espacios_abiertos"]
