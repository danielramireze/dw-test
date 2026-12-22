import re
from datetime import datetime, timezone

import pytest
from conftest import como, es_de_ahora

from app.db import get_conn
from app.routers.mensajes import LONGITUD_MAXIMA

FORMATO_FECHA = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"


def _consulta(sql: str, parametros: tuple = ()) -> list[dict]:
    conn = get_conn()
    try:
        return [dict(f) for f in conn.execute(sql, parametros).fetchall()]
    finally:
        conn.close()


def _mensajes_guardados() -> list[dict]:
    """La tabla de mensajes completa, para comprobar que una petición rechazada no guardó nada."""
    return _consulta("SELECT * FROM mensajes ORDER BY rowid")


def _usuarios() -> list[str]:
    return [u["id"] for u in _consulta("SELECT id FROM usuarios ORDER BY id")]


def _espacios(estatus: str) -> list[str]:
    return [e["id"] for e in _consulta("SELECT id FROM espacios WHERE estatus = ? ORDER BY id", (estatus,))]


def _participantes(espacio_id: str) -> set[str]:
    """El dueño del workspace del espacio y sus invitados, según las tablas."""
    filas = _consulta(
        "SELECT w.dueno_id AS id FROM espacios e JOIN workspaces w ON w.id = e.workspace_id WHERE e.id = ? "
        "UNION SELECT usuario_id FROM espacio_invitados WHERE espacio_id = ?",
        (espacio_id, espacio_id),
    )
    return {f["id"] for f in filas}


def _leer(client, espacio_id: str, usuario_id: str):
    return client.get(f"/api/espacios/{espacio_id}/mensajes", headers=como(usuario_id))


def _enviar(client, espacio_id: str, usuario_id: str, texto: str = "Hola"):
    return client.post(f"/api/espacios/{espacio_id}/mensajes", json={"texto": texto}, headers=como(usuario_id))


def _fijar_reloj(monkeypatch, fecha: str) -> None:
    """Hace que lo que se guarde a partir de aquí (mensajes, invitaciones) lleve esta fecha."""
    monkeypatch.setattr("app.routers.espacios.ahora", lambda: fecha)
    monkeypatch.setattr("app.routers.mensajes.ahora", lambda: fecha)


def _textos(client, espacio_id: str, usuario_id: str) -> list[str]:
    resp = _leer(client, espacio_id, usuario_id)
    assert resp.status_code == 200
    return [m["texto"] for m in resp.json()]


# ---------- Escribir y leer ----------


def test_un_espacio_sin_mensajes_regresa_lista_vacia(client):
    resp = _leer(client, "esp-001", "u-laura")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.parametrize(
    "usuario_id, nombre, empresa",
    [("u-laura", "Laura Méndez", "Pepsi"), ("u-marta", "Marta Solís", "Sabritas")],
    ids=["dueña", "cliente invitado"],
)
def test_un_participante_envia_un_mensaje(client, usuario_id, nombre, empresa):
    inicio = datetime.now(timezone.utc)
    resp = _enviar(client, "esp-001", usuario_id, "¿Ya vieron la página 3?")

    assert resp.status_code == 201
    mensaje = resp.json()
    # La forma exacta del contrato: { id, texto, enviado_en, autor: { id, nombre, empresa } }.
    assert mensaje.keys() == {"id", "texto", "enviado_en", "autor"}
    assert mensaje["texto"] == "¿Ya vieron la página 3?"
    assert re.match(FORMATO_FECHA, mensaje["enviado_en"])
    # enviado_en es el momento del envío, en UTC.
    assert es_de_ahora(mensaje["enviado_en"], inicio)
    assert mensaje["autor"] == {"id": usuario_id, "nombre": nombre, "empresa": empresa}
    # La lista devuelve el mismo mensaje, con la misma forma.
    assert _leer(client, "esp-001", usuario_id).json() == [mensaje]


def test_todos_los_participantes_ven_la_misma_conversacion(client):
    _enviar(client, "esp-003", "u-laura", "Les comparto el reporte")
    _enviar(client, "esp-003", "u-sofia", "Gracias, lo reviso")
    _enviar(client, "esp-003", "u-carlos", "Tengo una duda")

    esperado = ["Les comparto el reporte", "Gracias, lo reviso", "Tengo una duda"]
    lecturas = [_leer(client, "esp-003", u).json() for u in ("u-laura", "u-sofia", "u-carlos")]
    assert [m["texto"] for m in lecturas[0]] == esperado
    assert lecturas[0] == lecturas[1] == lecturas[2]
    assert [m["autor"]["id"] for m in lecturas[0]] == ["u-laura", "u-sofia", "u-carlos"]


def test_los_mensajes_se_listan_del_mas_antiguo_al_mas_reciente(client):
    # Se guardan desordenados directo en la base para comprobar que el orden lo da la fecha de envío.
    conn = get_conn()
    try:
        conn.executemany(
            "INSERT INTO mensajes (id, espacio_id, autor_id, texto, enviado_en) VALUES (?, 'esp-001', 'u-laura', ?, ?)",
            [
                ("msg-b", "segundo", "2024-06-11T10:00:00Z"),
                ("msg-c", "tercero", "2024-06-12T09:30:00Z"),
                ("msg-a", "primero", "2024-06-10T18:45:00Z"),
            ],
        )
        conn.commit()
    finally:
        conn.close()

    assert _textos(client, "esp-001", "u-marta") == ["primero", "segundo", "tercero"]


def test_los_mensajes_del_mismo_segundo_conservan_el_orden_de_envio(client):
    enviados = [f"mensaje {n}" for n in range(12)]
    for n, texto in enumerate(enviados):
        assert _enviar(client, "esp-001", "u-laura" if n % 2 else "u-marta", texto).status_code == 201

    # Doce envíos seguidos caen casi todos en el mismo segundo.
    assert len({m["enviado_en"] for m in _mensajes_guardados()}) < len(enviados)
    assert _textos(client, "esp-001", "u-laura") == enviados


def test_cada_mensaje_tiene_un_id_distinto(client):
    ids = [_enviar(client, "esp-001", "u-laura", "igual").json()["id"] for _ in range(20)]
    assert len(set(ids)) == 20


def test_los_mensajes_de_un_espacio_no_aparecen_en_otro(client):
    _enviar(client, "esp-001", "u-laura", "solo para esp-001")
    _enviar(client, "esp-002", "u-laura", "solo para esp-002")

    assert _textos(client, "esp-001", "u-laura") == ["solo para esp-001"]
    assert _textos(client, "esp-002", "u-laura") == ["solo para esp-002"]


def test_el_autor_es_el_usuario_del_header_aunque_el_cuerpo_diga_otro(client):
    resp = client.post(
        "/api/espacios/esp-001/mensajes",
        json={"texto": "Hola", "autor_id": "u-laura", "autor": {"id": "u-laura"}, "id": "msg-x", "enviado_en": "2020-01-01T00:00:00Z"},
        headers=como("u-marta"),
    )
    assert resp.status_code == 201
    mensaje = resp.json()
    assert mensaje["autor"]["id"] == "u-marta"
    assert mensaje["id"] != "msg-x"
    assert mensaje["enviado_en"] != "2020-01-01T00:00:00Z"
    assert _mensajes_guardados()[0]["autor_id"] == "u-marta"


def test_el_texto_se_guarda_sin_los_espacios_de_los_extremos(client):
    resp = _enviar(client, "esp-001", "u-laura", "  hola  a todos \n")
    assert resp.status_code == 201
    assert resp.json()["texto"] == "hola  a todos"


# ---------- Quién participa ----------


def test_cada_participante_lee_y_escribe_en_sus_espacios_abiertos(client):
    for espacio_id in _espacios("abierto"):
        for usuario_id in sorted(_participantes(espacio_id)):
            assert _enviar(client, espacio_id, usuario_id, f"de {usuario_id}").status_code == 201, (espacio_id, usuario_id)
            assert _leer(client, espacio_id, usuario_id).status_code == 200, (espacio_id, usuario_id)
        # Al final cada espacio tiene un mensaje por participante y ninguno de alguien más.
        autores = {m["autor_id"] for m in _mensajes_guardados() if m["espacio_id"] == espacio_id}
        assert autores == _participantes(espacio_id)


def test_quien_no_participa_no_lee_ni_escribe(client):
    # Para cada espacio, todos los usuarios que no son ni su dueño ni sus invitados: clientes sin
    # invitación, clientes invitados a otros espacios y el dueño del otro workspace.
    _enviar(client, "esp-001", "u-laura", "privado")
    antes = _mensajes_guardados()
    revisados = 0

    for espacio_id in _espacios("abierto") + _espacios("cerrado"):
        for usuario_id in sorted(set(_usuarios()) - _participantes(espacio_id)):
            assert _leer(client, espacio_id, usuario_id).status_code == 403, (espacio_id, usuario_id)
            assert _enviar(client, espacio_id, usuario_id).status_code == 403, (espacio_id, usuario_id)
            revisados += 1

    assert revisados > 0
    assert _mensajes_guardados() == antes


def test_quien_no_participa_recibe_403_aunque_el_cuerpo_sea_invalido(client):
    resp = client.post("/api/espacios/esp-001/mensajes", json={}, headers=como("u-ruben"))
    assert resp.status_code == 403


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "u-nadie"}], ids=["sin header", "usuario inexistente"])
def test_mensajes_sin_usuario_valido_regresa_401(client, headers):
    assert client.get("/api/espacios/esp-001/mensajes", headers=headers).status_code == 401
    assert client.post("/api/espacios/esp-001/mensajes", json={"texto": "Hola"}, headers=headers).status_code == 401
    assert _mensajes_guardados() == []


@pytest.mark.parametrize("usuario_id", ["u-laura", "u-marta"], ids=["dueña", "cliente"])
def test_mensajes_de_un_espacio_inexistente_regresa_404(client, usuario_id):
    assert _leer(client, "esp-nope", usuario_id).status_code == 404
    assert _enviar(client, "esp-nope", usuario_id).status_code == 404


# ---------- Espacio cerrado ----------


def test_no_se_puede_escribir_en_un_espacio_cerrado(client):
    cerrados = _espacios("cerrado")
    assert cerrados, "los datos de ejemplo deben traer espacios cerrados"
    for espacio_id in cerrados:
        for usuario_id in sorted(_participantes(espacio_id)):
            assert _enviar(client, espacio_id, usuario_id).status_code == 409, (espacio_id, usuario_id)
    assert _mensajes_guardados() == []


def test_los_mensajes_de_un_espacio_cerrado_se_siguen_leyendo(client):
    _enviar(client, "esp-001", "u-laura", "antes de cerrar")
    _enviar(client, "esp-001", "u-marta", "de acuerdo")

    assert client.post("/api/espacios/esp-001/cerrar", headers=como("u-laura")).status_code == 200

    for usuario_id in ("u-laura", "u-marta"):
        assert _textos(client, "esp-001", usuario_id) == ["antes de cerrar", "de acuerdo"]
        assert _enviar(client, "esp-001", usuario_id, "después de cerrar").status_code == 409
    assert _textos(client, "esp-001", "u-laura") == ["antes de cerrar", "de acuerdo"]


def test_los_espacios_cerrados_de_ejemplo_se_leen(client):
    for espacio_id in _espacios("cerrado"):
        for usuario_id in sorted(_participantes(espacio_id)):
            assert _leer(client, espacio_id, usuario_id).status_code == 200, (espacio_id, usuario_id)


# ---------- Validación del texto ----------


@pytest.mark.parametrize(
    "cuerpo",
    [{"texto": ""}, {"texto": "   "}, {"texto": "\n\t "}, {}, {"texto": None}, {"texto": 5}, {"texto": ["hola"]}, {"mensaje": "hola"}],
    ids=["vacío", "solo espacios", "saltos y tabuladores", "sin texto", "nulo", "número", "lista", "campo con otro nombre"],
)
def test_texto_invalido_regresa_422_y_no_guarda_nada(client, cuerpo):
    resp = client.post("/api/espacios/esp-001/mensajes", json=cuerpo, headers=como("u-laura"))
    assert resp.status_code == 422
    assert _mensajes_guardados() == []


def test_el_texto_tiene_una_longitud_maxima(client):
    assert _enviar(client, "esp-001", "u-laura", "a" * LONGITUD_MAXIMA).status_code == 201
    assert _enviar(client, "esp-001", "u-laura", "a" * (LONGITUD_MAXIMA + 1)).status_code == 422
    assert [len(m["texto"]) for m in _mensajes_guardados()] == [LONGITUD_MAXIMA]


def test_el_texto_se_guarda_tal_cual_sin_interpretarlo(client):
    # Comillas, etiquetas y emojis: es texto, no SQL ni HTML.
    texto = "Robert'); DROP TABLE mensajes;-- <b>hola</b> \"ok\" 😀 ñ"
    assert _enviar(client, "esp-001", "u-laura", texto).status_code == 201
    assert _textos(client, "esp-001", "u-marta") == [texto]


# ---------- Quitar y volver a invitar ----------


def test_el_cliente_quitado_deja_de_leer_y_escribir_mensajes(client):
    _enviar(client, "esp-009", "u-elena", "Hola Diego")
    assert _leer(client, "esp-009", "u-elena").status_code == 200

    assert client.delete("/api/espacios/esp-009/invitados/u-elena", headers=como("u-diego")).status_code == 204

    assert _leer(client, "esp-009", "u-elena").status_code == 403
    assert _enviar(client, "esp-009", "u-elena", "¿sigo aquí?").status_code == 403
    assert [m["texto"] for m in _mensajes_guardados()] == ["Hola Diego"]


def test_los_mensajes_de_un_cliente_quitado_se_conservan_con_su_nombre(client):
    _enviar(client, "esp-009", "u-elena", "Mi comentario")
    assert client.delete("/api/espacios/esp-009/invitados/u-elena", headers=como("u-diego")).status_code == 204

    mensajes = _leer(client, "esp-009", "u-diego").json()

    assert [m["texto"] for m in mensajes] == ["Mi comentario"]
    assert mensajes[0]["autor"] == {"id": "u-elena", "nombre": "Elena Paz", "empresa": "Soriana"}


def test_un_cliente_reinvitado_ve_el_historial_completo(client, monkeypatch):
    # Cada paso ocurre a una hora distinta: la nueva invitación es posterior a todos los mensajes,
    # así que un servidor que mostrara solo lo enviado desde la invitación no pasaría la prueba.
    _fijar_reloj(monkeypatch, "2099-01-01T10:00:00Z")
    _enviar(client, "esp-009", "u-elena", "antes de que me quitaran")
    assert client.delete("/api/espacios/esp-009/invitados/u-elena", headers=como("u-diego")).status_code == 204
    _fijar_reloj(monkeypatch, "2099-01-01T11:00:00Z")
    _enviar(client, "esp-009", "u-diego", "mientras no estaba")

    _fijar_reloj(monkeypatch, "2099-01-01T12:00:00Z")
    resp = client.post("/api/espacios/esp-009/invitados", json={"usuario_id": "u-elena"}, headers=como("u-diego"))
    assert resp.status_code == 201
    assert resp.json()["invitado_en"] == "2099-01-01T12:00:00Z"

    # Ve lo anterior, lo que se escribió en su ausencia, y puede volver a escribir.
    assert _textos(client, "esp-009", "u-elena") == ["antes de que me quitaran", "mientras no estaba"]
    assert _enviar(client, "esp-009", "u-elena", "ya volví").status_code == 201
    assert _textos(client, "esp-009", "u-diego") == ["antes de que me quitaran", "mientras no estaba", "ya volví"]


def test_un_cliente_recien_invitado_ve_los_mensajes_anteriores(client, monkeypatch):
    _fijar_reloj(monkeypatch, "2099-01-01T10:00:00Z")
    _enviar(client, "esp-001", "u-laura", "antes de invitar a Rubén")
    assert _leer(client, "esp-001", "u-ruben").status_code == 403

    # La invitación es posterior al mensaje.
    _fijar_reloj(monkeypatch, "2099-01-01T12:00:00Z")
    resp = client.post("/api/espacios/esp-001/invitados", json={"usuario_id": "u-ruben"}, headers=como("u-laura"))
    assert resp.status_code == 201

    assert _textos(client, "esp-001", "u-ruben") == ["antes de invitar a Rubén"]
