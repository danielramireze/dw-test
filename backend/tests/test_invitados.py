import re
from datetime import datetime, timezone

import pytest
from conftest import como, es_de_ahora

from app.db import get_conn

FORMATO_FECHA = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"


def _consulta(sql: str, parametros: tuple = ()) -> list[dict]:
    conn = get_conn()
    try:
        return [dict(f) for f in conn.execute(sql, parametros).fetchall()]
    finally:
        conn.close()


def _invitaciones() -> list[dict]:
    """La tabla de invitaciones completa, para comprobar que una petición rechazada no cambió nada."""
    return _consulta("SELECT * FROM espacio_invitados ORDER BY espacio_id, usuario_id")


def _espacios_con_dueno(estatus: str) -> list[dict]:
    return _consulta(
        "SELECT e.id, e.reporte_id, w.dueno_id FROM espacios e JOIN workspaces w ON w.id = e.workspace_id "
        "WHERE e.estatus = ? ORDER BY e.id",
        (estatus,),
    )


def _invitaciones_con_dueno(estatus: str) -> list[dict]:
    """Cada invitación de los espacios con ese estatus, con el dueño que puede cambiarla."""
    return _consulta(
        "SELECT ei.espacio_id, ei.usuario_id, e.reporte_id, w.dueno_id FROM espacio_invitados ei "
        "JOIN espacios e ON e.id = ei.espacio_id JOIN workspaces w ON w.id = e.workspace_id "
        "WHERE e.estatus = ? ORDER BY ei.espacio_id, ei.usuario_id",
        (estatus,),
    )


def _usuarios(tipo: str) -> list[str]:
    return [u["id"] for u in _consulta("SELECT id FROM usuarios WHERE tipo = ? ORDER BY id", (tipo,))]


def _esta_invitado(espacio_id: str, usuario_id: str) -> bool:
    return any(i["espacio_id"] == espacio_id and i["usuario_id"] == usuario_id for i in _invitaciones())


def _ids(client, usuario_id: str, estatus: str = "abierto") -> list[str]:
    resp = client.get(f"/api/espacios?estatus={estatus}", headers=como(usuario_id))
    assert resp.status_code == 200
    return [e["id"] for e in resp.json()]


def _invitar(client, espacio_id: str, usuario_id: str, como_quien: str):
    return client.post(
        f"/api/espacios/{espacio_id}/invitados", json={"usuario_id": usuario_id}, headers=como(como_quien)
    )


def _quitar(client, espacio_id: str, usuario_id: str, como_quien: str):
    return client.delete(f"/api/espacios/{espacio_id}/invitados/{usuario_id}", headers=como(como_quien))


# ---------- Invitar ----------


def test_dueno_invita_a_un_cliente(client):
    inicio = datetime.now(timezone.utc)
    resp = _invitar(client, "esp-001", "u-ruben", "u-laura")

    assert resp.status_code == 201
    datos = resp.json()
    assert datos.keys() == {"id", "nombre", "empresa", "invitado_en"}
    assert (datos["id"], datos["nombre"], datos["empresa"]) == ("u-ruben", "Rubén Ortega", "Walmart")
    assert re.match(FORMATO_FECHA, datos["invitado_en"])
    # invitado_en es el momento de la invitación, en UTC.
    assert es_de_ahora(datos["invitado_en"], inicio)
    # El detalle del espacio lo lista con los mismos datos que devolvió la invitación.
    detalle = client.get("/api/espacios/esp-001", headers=como("u-laura")).json()
    assert datos in detalle["invitados"]


def test_el_cliente_invitado_empieza_a_ver_el_espacio_y_su_reporte(client):
    # Rubén no está invitado a ningún espacio en los datos de ejemplo.
    assert client.get("/api/espacios/esp-001", headers=como("u-ruben")).status_code == 403
    assert client.get("/api/reportes/rep-001/html?usuario_id=u-ruben").status_code == 403
    assert _ids(client, "u-ruben") == []

    assert _invitar(client, "esp-001", "u-ruben", "u-laura").status_code == 201

    assert client.get("/api/espacios/esp-001", headers=como("u-ruben")).status_code == 200
    assert client.get("/api/reportes/rep-001/html?usuario_id=u-ruben").status_code == 200
    assert _ids(client, "u-ruben") == ["esp-001"]


def test_ningun_cliente_puede_invitar(client):
    # Incluye a los clientes que ya están invitados al espacio.
    antes = _invitaciones()
    for cliente in _usuarios("cliente"):
        for espacio in _espacios_con_dueno("abierto"):
            resp = _invitar(client, espacio["id"], "u-ruben", cliente)
            assert resp.status_code == 403, (cliente, espacio["id"])
    assert _invitaciones() == antes


def test_un_dueno_no_puede_invitar_en_espacios_de_otro_workspace(client):
    antes = _invitaciones()
    ajenos = [
        (dueno, e["id"]) for dueno in _usuarios("dueno") for e in _espacios_con_dueno("abierto") if e["dueno_id"] != dueno
    ]
    assert ajenos, "los datos de ejemplo deben traer más de un workspace con espacios abiertos"
    for dueno, espacio_id in ajenos:
        assert _invitar(client, espacio_id, "u-ruben", dueno).status_code == 403, (dueno, espacio_id)
    assert _invitaciones() == antes


def test_invitar_a_un_usuario_inexistente_regresa_404(client):
    antes = _invitaciones()
    assert _invitar(client, "esp-001", "u-nadie", "u-laura").status_code == 404
    assert _invitaciones() == antes


def test_invitar_a_un_usuario_que_no_es_cliente_regresa_422(client):
    # Ningún dueño puede ser invitado, ni siquiera el dueño del propio espacio.
    antes = _invitaciones()
    for dueno in _usuarios("dueno"):
        assert _invitar(client, "esp-001", dueno, "u-laura").status_code == 422, dueno
    assert _invitaciones() == antes


def test_invitar_a_un_cliente_ya_invitado_regresa_409(client):
    antes = _invitaciones()
    ya_invitados = _invitaciones_con_dueno("abierto")
    assert ya_invitados, "los datos de ejemplo deben traer invitados en espacios abiertos"
    for inv in ya_invitados:
        resp = _invitar(client, inv["espacio_id"], inv["usuario_id"], inv["dueno_id"])
        assert resp.status_code == 409, inv
    # No se duplica la invitación ni se cambia su fecha.
    assert _invitaciones() == antes


def test_no_se_puede_invitar_en_un_espacio_cerrado(client):
    antes = _invitaciones()
    cerrados = _espacios_con_dueno("cerrado")
    assert cerrados, "los datos de ejemplo deben traer espacios cerrados"
    for espacio in cerrados:
        for cliente in _usuarios("cliente"):
            resp = _invitar(client, espacio["id"], cliente, espacio["dueno_id"])
            assert resp.status_code == 409, (espacio["id"], cliente)
    assert _invitaciones() == antes


def test_no_se_puede_invitar_despues_de_cerrar_el_espacio(client):
    assert client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura")).status_code == 200
    assert _invitar(client, "esp-001", "u-ruben", "u-laura").status_code == 409
    assert not _esta_invitado("esp-001", "u-ruben")


@pytest.mark.parametrize(
    "cuerpo",
    [{}, {"usuario_id": None}, {"usuario_id": 5}, {"usuario": "u-ruben"}],
    ids=["vacío", "nulo", "número", "campo con otro nombre"],
)
def test_invitar_con_cuerpo_invalido_regresa_422(client, cuerpo):
    antes = _invitaciones()
    resp = client.post("/api/espacios/esp-001/invitados", json=cuerpo, headers=como("u-laura"))
    assert resp.status_code == 422
    assert _invitaciones() == antes


def test_quien_no_tiene_permiso_recibe_403_aunque_el_cuerpo_sea_invalido(client):
    # El permiso se revisa antes que los datos: un cliente no recibe pistas sobre lo que espera el endpoint.
    resp = client.post("/api/espacios/esp-001/invitados", json={}, headers=como("u-marta"))
    assert resp.status_code == 403


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "u-nadie"}], ids=["sin header", "usuario inexistente"])
def test_invitar_y_quitar_sin_usuario_valido_regresa_401(client, headers):
    antes = _invitaciones()
    invitar = client.post("/api/espacios/esp-001/invitados", json={"usuario_id": "u-ruben"}, headers=headers)
    quitar = client.delete("/api/espacios/esp-001/invitados/u-marta", headers=headers)
    assert (invitar.status_code, quitar.status_code) == (401, 401)
    assert _invitaciones() == antes


@pytest.mark.parametrize("usuario_id", ["u-laura", "u-marta"], ids=["dueña", "cliente"])
def test_invitar_y_quitar_en_un_espacio_inexistente_regresa_404(client, usuario_id):
    assert _invitar(client, "esp-nope", "u-ruben", usuario_id).status_code == 404
    assert _quitar(client, "esp-nope", "u-marta", usuario_id).status_code == 404


# ---------- Quitar ----------


def test_dueno_quita_a_un_cliente(client):
    assert _esta_invitado("esp-001", "u-marta")

    resp = _quitar(client, "esp-001", "u-marta", "u-laura")

    assert resp.status_code == 204
    assert resp.content == b""
    assert not _esta_invitado("esp-001", "u-marta")
    detalle = client.get("/api/espacios/esp-001", headers=como("u-laura")).json()
    assert "u-marta" not in {i["id"] for i in detalle["invitados"]}


def test_quitar_solo_borra_esa_invitacion(client):
    antes = _invitaciones()
    assert _quitar(client, "esp-003", "u-sofia", "u-laura").status_code == 204
    # Carlos sigue invitado a esp-003 y Sofía a sus otros espacios.
    assert _invitaciones() == [i for i in antes if (i["espacio_id"], i["usuario_id"]) != ("esp-003", "u-sofia")]


def test_el_cliente_quitado_deja_de_ver_el_espacio_y_su_reporte(client):
    # Elena solo ve rep-005 por esp-009: en el resto de los datos de ejemplo cada cliente tiene otro
    # espacio con el mismo reporte y lo seguiría viendo.
    assert client.get("/api/espacios/esp-009", headers=como("u-elena")).status_code == 200
    assert client.get("/api/reportes/rep-005/html?usuario_id=u-elena").status_code == 200
    assert "esp-009" in _ids(client, "u-elena")

    assert _quitar(client, "esp-009", "u-elena", "u-diego").status_code == 204

    assert client.get("/api/espacios/esp-009", headers=como("u-elena")).status_code == 403
    assert client.get("/api/reportes/rep-005/html?usuario_id=u-elena").status_code == 403
    assert "esp-009" not in _ids(client, "u-elena")


def test_cada_cliente_quitado_pierde_el_acceso_de_inmediato(client):
    # Recorre todas las invitaciones de los espacios abiertos. Tras quitar cada una, el cliente pierde el
    # espacio; el reporte solo lo conserva si sigue invitado a otro espacio que use ese mismo reporte.
    invitaciones = _invitaciones_con_dueno("abierto")
    assert invitaciones

    for inv in invitaciones:
        espacio_id, cliente, reporte_id = inv["espacio_id"], inv["usuario_id"], inv["reporte_id"]
        assert _quitar(client, espacio_id, cliente, inv["dueno_id"]).status_code == 204, inv

        assert client.get(f"/api/espacios/{espacio_id}", headers=como(cliente)).status_code == 403, inv
        assert espacio_id not in _ids(client, cliente), inv
        otros_con_ese_reporte = _consulta(
            "SELECT 1 FROM espacio_invitados ei JOIN espacios e ON e.id = ei.espacio_id "
            "WHERE ei.usuario_id = ? AND e.reporte_id = ?",
            (cliente, reporte_id),
        )
        esperado = 200 if otros_con_ese_reporte else 403
        reporte = client.get(f"/api/reportes/{reporte_id}/html?usuario_id={cliente}")
        assert reporte.status_code == esperado, inv


def test_ningun_cliente_puede_quitar_invitados(client):
    # Tampoco a sí mismo: solo el dueño quita clientes.
    antes = _invitaciones()
    for cliente in _usuarios("cliente"):
        for inv in _invitaciones_con_dueno("abierto"):
            resp = _quitar(client, inv["espacio_id"], inv["usuario_id"], cliente)
            assert resp.status_code == 403, (cliente, inv)
    assert _invitaciones() == antes


def test_un_dueno_no_puede_quitar_invitados_de_otro_workspace(client):
    antes = _invitaciones()
    ajenas = [
        (dueno, inv) for dueno in _usuarios("dueno") for inv in _invitaciones_con_dueno("abierto") if inv["dueno_id"] != dueno
    ]
    assert ajenas
    for dueno, inv in ajenas:
        assert _quitar(client, inv["espacio_id"], inv["usuario_id"], dueno).status_code == 403, (dueno, inv)
    assert _invitaciones() == antes


@pytest.mark.parametrize(
    "usuario_id", ["u-ruben", "u-nadie", "u-laura"], ids=["cliente no invitado", "usuario inexistente", "la dueña"]
)
def test_quitar_a_quien_no_esta_invitado_regresa_404(client, usuario_id):
    antes = _invitaciones()
    assert _quitar(client, "esp-001", usuario_id, "u-laura").status_code == 404
    assert _invitaciones() == antes


def test_quitar_dos_veces_al_mismo_cliente_regresa_404(client):
    assert _quitar(client, "esp-001", "u-marta", "u-laura").status_code == 204
    assert _quitar(client, "esp-001", "u-marta", "u-laura").status_code == 404


def test_no_se_puede_quitar_invitados_de_un_espacio_cerrado(client):
    antes = _invitaciones()
    en_cerrados = _invitaciones_con_dueno("cerrado")
    assert en_cerrados, "los datos de ejemplo deben traer invitados en espacios cerrados"
    for inv in en_cerrados:
        assert _quitar(client, inv["espacio_id"], inv["usuario_id"], inv["dueno_id"]).status_code == 409, inv
    assert _invitaciones() == antes


def test_no_se_puede_quitar_despues_de_cerrar_el_espacio(client):
    assert client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura")).status_code == 200
    assert _quitar(client, "esp-001", "u-marta", "u-laura").status_code == 409
    assert _esta_invitado("esp-001", "u-marta")


def test_un_cliente_quitado_se_puede_volver_a_invitar(client):
    assert _quitar(client, "esp-009", "u-elena", "u-diego").status_code == 204
    assert client.get("/api/espacios/esp-009", headers=como("u-elena")).status_code == 403

    assert _invitar(client, "esp-009", "u-elena", "u-diego").status_code == 201

    assert client.get("/api/espacios/esp-009", headers=como("u-elena")).status_code == 200
    assert client.get("/api/reportes/rep-005/html?usuario_id=u-elena").status_code == 200


# ---------- Clientes invitables, para el selector "Invitar cliente" ----------


def _invitables(client, espacio_id: str, como_quien: str):
    return client.get(f"/api/espacios/{espacio_id}/invitables", headers=como(como_quien))


def test_el_dueno_lista_a_los_clientes_que_no_estan_invitados_al_espacio(client):
    # Recorre todos los espacios, abiertos y cerrados, y compara con lo que dicen las tablas.
    clientes = _consulta("SELECT id, nombre, empresa FROM usuarios WHERE tipo = 'cliente' ORDER BY nombre")
    espacios = _espacios_con_dueno("abierto") + _espacios_con_dueno("cerrado")
    assert clientes and espacios

    for espacio in espacios:
        invitados = {i["usuario_id"] for i in _invitaciones() if i["espacio_id"] == espacio["id"]}
        resp = _invitables(client, espacio["id"], espacio["dueno_id"])
        assert resp.status_code == 200
        # Solo clientes sin invitación en ese espacio, ordenados por nombre y sin el correo.
        assert resp.json() == [c for c in clientes if c["id"] not in invitados], espacio


def test_invitables_de_un_espacio_de_ejemplo(client):
    # A esp-003 están invitados Sofía y Carlos; quedan los otros tres clientes.
    resp = _invitables(client, "esp-003", "u-laura")
    assert [c["id"] for c in resp.json()] == ["u-elena", "u-marta", "u-ruben"]
    assert all(c.keys() == {"id", "nombre", "empresa"} for c in resp.json())


def test_la_lista_de_invitables_cambia_al_invitar_y_al_quitar(client):
    def ids():
        return [c["id"] for c in _invitables(client, "esp-001", "u-laura").json()]

    assert "u-ruben" in ids() and "u-marta" not in ids()

    assert _invitar(client, "esp-001", "u-ruben", "u-laura").status_code == 201
    assert "u-ruben" not in ids()

    assert _quitar(client, "esp-001", "u-marta", "u-laura").status_code == 204
    assert "u-marta" in ids()


def test_espacio_con_todos_los_clientes_invitados_no_tiene_invitables(client):
    for cliente in _usuarios("cliente"):
        if not _esta_invitado("esp-001", cliente):
            assert _invitar(client, "esp-001", cliente, "u-laura").status_code == 201
    resp = _invitables(client, "esp-001", "u-laura")
    assert resp.status_code == 200
    assert resp.json() == []


def test_solo_el_dueno_del_espacio_lista_los_invitables(client):
    # Ni los clientes, invitados o no, ni el dueño de otro workspace.
    for espacio in _espacios_con_dueno("abierto"):
        for usuario in _usuarios("cliente") + _usuarios("dueno"):
            esperado = 200 if usuario == espacio["dueno_id"] else 403
            assert _invitables(client, espacio["id"], usuario).status_code == esperado, (espacio["id"], usuario)


def test_invitables_sin_usuario_valido_o_con_espacio_inexistente(client):
    assert client.get("/api/espacios/esp-001/invitables").status_code == 401
    assert _invitables(client, "esp-001", "u-nadie").status_code == 401
    assert _invitables(client, "esp-nope", "u-laura").status_code == 404
