from conftest import como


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
