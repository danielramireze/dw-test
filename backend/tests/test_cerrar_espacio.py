import re
from datetime import datetime, timedelta, timezone

import pytest
from conftest import como

from app.db import get_conn

FORMATO_FECHA = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"


def _consulta(sql: str, parametros: tuple = ()) -> list[dict]:
    conn = get_conn()
    try:
        return [dict(f) for f in conn.execute(sql, parametros).fetchall()]
    finally:
        conn.close()


def _espacios() -> list[dict]:
    """La tabla de espacios completa, para comprobar que una petición rechazada no cambió nada."""
    return _consulta("SELECT * FROM espacios ORDER BY id")


def _espacios_con_dueno(estatus: str) -> list[dict]:
    return _consulta(
        "SELECT e.id, e.workspace_id, w.dueno_id FROM espacios e JOIN workspaces w ON w.id = e.workspace_id "
        "WHERE e.estatus = ? ORDER BY e.id",
        (estatus,),
    )


def _usuarios(tipo: str) -> list[str]:
    return [u["id"] for u in _consulta("SELECT id FROM usuarios WHERE tipo = ? ORDER BY id", (tipo,))]


def _ids(client, usuario_id: str, estatus: str) -> list[str]:
    resp = client.get(f"/api/espacios?estatus={estatus}", headers=como(usuario_id))
    assert resp.status_code == 200
    return [e["id"] for e in resp.json()]


def test_dueno_cierra_su_espacio(client):
    antes = datetime.now(timezone.utc).replace(microsecond=0)
    resp = client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura"))
    despues = datetime.now(timezone.utc) + timedelta(seconds=1)

    assert resp.status_code == 200
    datos = resp.json()
    assert datos["id"] == "esp-001"
    assert datos["estatus"] == "cerrado"
    # La fecha de cierre es la del momento de la petición, en el mismo formato que el resto de las fechas.
    assert re.match(FORMATO_FECHA, datos["cerrado_en"])
    cerrado = datetime.strptime(datos["cerrado_en"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert antes <= cerrado <= despues


def test_cerrar_responde_con_la_misma_forma_que_el_detalle(client):
    detalle_antes = client.get("/api/espacios/esp-001", headers=como("u-laura")).json()

    resp = client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura"))

    assert resp.status_code == 200
    datos = resp.json()
    # Mismos campos que GET /api/espacios/{id}, y solo cambian el estatus y la fecha de cierre.
    assert datos.keys() == detalle_antes.keys()
    assert {**datos, "estatus": "abierto", "cerrado_en": None} == detalle_antes
    assert datos == client.get("/api/espacios/esp-001", headers=como("u-laura")).json()


def test_cada_dueno_puede_cerrar_los_espacios_abiertos_de_su_workspace(client):
    abiertos = _espacios_con_dueno("abierto")
    assert abiertos, "los datos de ejemplo deben traer espacios abiertos"

    for espacio in abiertos:
        resp = client.post(f"/api/espacios/{espacio['id']}/cerrar", headers=como(espacio["dueno_id"]))
        assert resp.status_code == 200, espacio

    assert _espacios_con_dueno("abierto") == []
    assert all(e["cerrado_en"] for e in _espacios())


def test_ningun_cliente_puede_cerrar_un_espacio(client):
    # Incluye a los clientes invitados al espacio: estar invitado no da permiso de cerrarlo.
    antes = _espacios()
    invitaciones = _consulta("SELECT espacio_id, usuario_id FROM espacio_invitados")
    abiertos = _espacios_con_dueno("abierto")
    assert any(i["espacio_id"] == e["id"] for i in invitaciones for e in abiertos)

    for cliente in _usuarios("cliente"):
        for espacio in abiertos:
            resp = client.post(f"/api/espacios/{espacio['id']}/cerrar", headers=como(cliente))
            assert resp.status_code == 403, (cliente, espacio["id"])

    assert _espacios() == antes


def test_un_dueno_no_puede_cerrar_espacios_de_otro_workspace(client):
    antes = _espacios()
    ajenos = [
        (dueno, espacio["id"])
        for dueno in _usuarios("dueno")
        for espacio in _espacios_con_dueno("abierto")
        if espacio["dueno_id"] != dueno
    ]
    assert ajenos, "los datos de ejemplo deben traer más de un workspace con espacios abiertos"

    for dueno, espacio_id in ajenos:
        resp = client.post(f"/api/espacios/{espacio_id}/cerrar", headers=como(dueno))
        assert resp.status_code == 403, (dueno, espacio_id)

    assert _espacios() == antes


def test_cerrar_un_espacio_ya_cerrado_regresa_409_y_conserva_la_fecha(client):
    antes = _espacios()
    cerrados = _espacios_con_dueno("cerrado")
    assert cerrados, "los datos de ejemplo deben traer espacios cerrados"

    for espacio in cerrados:
        resp = client.post(f"/api/espacios/{espacio['id']}/cerrar", headers=como(espacio["dueno_id"]))
        assert resp.status_code == 409, espacio

    assert _espacios() == antes


def test_cerrar_dos_veces_el_mismo_espacio_regresa_409(client):
    primera = client.post("/api/espacios/esp-002/cerrar", headers=como("u-laura"))
    assert primera.status_code == 200
    tras_primera = _espacios()

    segunda = client.post("/api/espacios/esp-002/cerrar", headers=como("u-laura"))

    assert segunda.status_code == 409
    assert _espacios() == tras_primera


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "u-nadie"}], ids=["sin header", "usuario inexistente"])
def test_cerrar_sin_usuario_valido_regresa_401(client, headers):
    antes = _espacios()
    resp = client.post("/api/espacios/esp-001/cerrar", headers=headers)
    assert resp.status_code == 401
    assert _espacios() == antes


@pytest.mark.parametrize("usuario_id", ["u-laura", "u-marta"], ids=["dueña", "cliente"])
def test_cerrar_un_espacio_inexistente_regresa_404(client, usuario_id):
    resp = client.post("/api/espacios/esp-nope/cerrar", headers=como(usuario_id))
    assert resp.status_code == 404


def test_un_cliente_recibe_403_aunque_el_espacio_ya_este_cerrado(client):
    # El permiso se revisa antes que el estado: un cliente no se entera por el 409 de si está cerrado.
    resp = client.post("/api/espacios/esp-005/cerrar", headers=como("u-marta"))
    assert resp.status_code == 403


def test_un_espacio_cerrado_deja_de_contar_en_la_metrica(client):
    antes = client.get("/api/workspace", headers=como("u-laura")).json()["espacios_abiertos"]

    client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura"))

    despues = client.get("/api/workspace", headers=como("u-laura")).json()["espacios_abiertos"]
    assert despues == antes - 1
    # La métrica de otro workspace no cambia.
    assert client.get("/api/workspace", headers=como("u-diego")).json()["espacios_abiertos"] == 2


@pytest.mark.parametrize("usuario_id", ["u-laura", "u-marta"], ids=["dueña", "cliente invitado"])
def test_un_espacio_cerrado_pasa_a_la_lista_de_cerrados_y_sale_primero(client, usuario_id):
    assert "esp-001" in _ids(client, usuario_id, "abierto")
    cerrados_antes = _ids(client, usuario_id, "cerrado")

    client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura"))

    assert "esp-001" not in _ids(client, usuario_id, "abierto")
    # Es el cierre más reciente, así que encabeza la lista; los demás conservan su orden.
    assert _ids(client, usuario_id, "cerrado") == ["esp-001", *cerrados_antes]


def test_el_invitado_sigue_viendo_el_espacio_y_su_reporte_despues_de_cerrarlo(client):
    client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura"))

    detalle = client.get("/api/espacios/esp-001", headers=como("u-marta"))
    assert detalle.status_code == 200
    assert detalle.json()["estatus"] == "cerrado"
    reporte = client.get(f"/api/reportes/{detalle.json()['reporte_id']}/html?usuario_id=u-marta")
    assert reporte.status_code == 200
