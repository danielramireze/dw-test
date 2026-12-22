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


def _ids(client, usuario_id: str, estatus: str) -> list[str]:
    """Ids de la lista de espacios de un usuario, en el orden en que los devuelve la API."""
    resp = client.get(f"/api/espacios?estatus={estatus}", headers=como(usuario_id))
    assert resp.status_code == 200
    return [e["id"] for e in resp.json()]


def test_dueno_lista_abiertos_por_fecha_de_creacion_mas_reciente_primero(client):
    # Creados: esp-003 en agosto, esp-002 en julio, esp-001 en junio y esp-004 en mayo.
    assert _ids(client, "u-laura", "abierto") == ["esp-003", "esp-002", "esp-001", "esp-004"]


def test_dueno_lista_cerrados_por_fecha_de_cierre_mas_reciente_primero(client):
    # Cerrados: esp-007 el 15 de mayo, esp-005 el 30 de abril y esp-006 el 10 de abril.
    # Por fecha de creación el orden sería el inverso: esp-006, esp-005, esp-007.
    assert _ids(client, "u-laura", "cerrado") == ["esp-007", "esp-005", "esp-006"]


def test_cliente_lista_abiertos_por_fecha_de_creacion_mas_reciente_primero(client):
    # Sofía: esp-003 creado en agosto, esp-002 en julio y esp-008 en junio.
    assert _ids(client, "u-sofia", "abierto") == ["esp-003", "esp-002", "esp-008"]


def test_cliente_lista_cerrados_por_fecha_de_cierre_mas_reciente_primero(client):
    # En los datos de ejemplo ningún cliente tiene más de un espacio cerrado: se invita a Sofía a otros dos.
    conn = get_conn()
    try:
        conn.executemany(
            "INSERT INTO espacio_invitados VALUES (?, 'u-sofia', '2024-01-01T00:00:00Z')",
            [("esp-005",), ("esp-007",)],
        )
        conn.commit()
    finally:
        conn.close()

    assert _ids(client, "u-sofia", "cerrado") == ["esp-007", "esp-005", "esp-006"]


@pytest.mark.parametrize("estatus, campo", [("abierto", "creado_en"), ("cerrado", "cerrado_en")])
def test_las_listas_de_todos_los_usuarios_salen_ordenadas(client, estatus, campo):
    conn = get_conn()
    try:
        usuarios = [f["id"] for f in conn.execute("SELECT id FROM usuarios")]
    finally:
        conn.close()

    for usuario_id in usuarios:
        resp = client.get(f"/api/espacios?estatus={estatus}", headers=como(usuario_id))
        fechas = [e[campo] for e in resp.json()]
        assert fechas == sorted(fechas, reverse=True), f"lista de {estatus}s de {usuario_id}"


def test_los_espacios_del_mismo_segundo_salen_del_mas_reciente_al_mas_antiguo(client, monkeypatch):
    # Las fechas no guardan fracciones de segundo: se fija el reloj para que todos empaten.
    monkeypatch.setattr("app.routers.espacios.ahora", lambda: "2099-01-01T00:00:00Z")
    conn = get_conn()
    try:
        workspaces = conn.execute(
            "SELECT w.dueno_id, MIN(r.id) AS reporte_id FROM workspaces w "
            "JOIN reportes r ON r.workspace_id = w.id GROUP BY w.id"
        ).fetchall()
        cliente = conn.execute("SELECT id FROM usuarios WHERE tipo = 'cliente' ORDER BY id").fetchone()["id"]
    finally:
        conn.close()
    assert workspaces, "los datos de ejemplo deben traer workspaces con reportes"

    for ws in workspaces:
        creados = []
        for n in range(4):
            resp = client.post(
                "/api/espacios",
                json={"nombre": f"Empate {n}", "reporte_id": ws["reporte_id"], "invitados": [cliente]},
                headers=como(ws["dueno_id"]),
            )
            assert resp.status_code == 201
            creados.append(resp.json()["id"])
        esperado = creados[::-1]

        # Abiertos: gana el creado al último, para el dueño y para el cliente invitado.
        assert _ids(client, ws["dueno_id"], "abierto")[:4] == esperado, ws["dueno_id"]
        assert [i for i in _ids(client, cliente, "abierto") if i in creados] == esperado

        # Cerrados en el mismo segundo: el desempate es el mismo.
        for espacio_id in creados:
            assert client.post(f"/api/espacios/{espacio_id}/cerrar", headers=como(ws["dueno_id"])).status_code == 200
        assert _ids(client, ws["dueno_id"], "cerrado")[:4] == esperado, ws["dueno_id"]
        assert [i for i in _ids(client, cliente, "cerrado") if i in creados] == esperado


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


def _totales() -> tuple[int, int]:
    """Cuenta espacios e invitaciones directo en la base, para comprobar que un rechazo no creó nada."""
    conn = get_conn()
    try:
        espacios = conn.execute("SELECT COUNT(*) FROM espacios").fetchone()[0]
        invitaciones = conn.execute("SELECT COUNT(*) FROM espacio_invitados").fetchone()[0]
        return espacios, invitaciones
    finally:
        conn.close()


@pytest.mark.parametrize(
    "nombre",
    [" ", "     ", "\t", "\n", " \t \n ", "\u00a0", "\u3000"],
    ids=["un espacio", "varios espacios", "tabulador", "salto de línea", "mezcla", "espacio duro", "espacio ideográfico"],
)
def test_nombre_solo_con_espacios_regresa_422_y_no_crea_el_espacio(client, nombre):
    antes = _totales()
    resp = client.post(
        "/api/espacios", json={"nombre": nombre, "reporte_id": "rep-001"}, headers=como("u-laura")
    )
    assert resp.status_code == 422
    assert _totales() == antes


def test_el_nombre_se_guarda_sin_los_espacios_de_los_extremos(client):
    resp = client.post(
        "/api/espacios", json={"nombre": "  Lanzamiento  de verano \n", "reporte_id": "rep-001"}, headers=como("u-laura")
    )
    assert resp.status_code == 201
    # Los espacios interiores se conservan tal cual.
    assert resp.json()["nombre"] == "Lanzamiento  de verano"
    detalle = client.get(f"/api/espacios/{resp.json()['id']}", headers=como("u-laura")).json()
    assert detalle["nombre"] == "Lanzamiento  de verano"


@pytest.mark.parametrize(
    "nombre, esperado",
    [("a", 201), ("a" * 80, 201), ("a" * 81, 422), ("  " + "a" * 80 + "  ", 201), ("  " + "a" * 81 + "  ", 422)],
    ids=["1 carácter", "80 caracteres", "81 caracteres", "80 con espacios alrededor", "81 con espacios alrededor"],
)
def test_la_longitud_del_nombre_se_mide_sin_los_espacios_de_los_extremos(client, nombre, esperado):
    antes = _totales()
    resp = client.post(
        "/api/espacios", json={"nombre": nombre, "reporte_id": "rep-001"}, headers=como("u-laura")
    )
    assert resp.status_code == esperado
    if esperado == 201:
        assert resp.json()["nombre"] == nombre.strip()
    else:
        assert _totales() == antes


@pytest.mark.parametrize(
    "cuerpo",
    [
        pytest.param({"nombre": "Reporte ajeno", "reporte_id": "rep-004"}, id="reporte de otro workspace"),
        pytest.param({"nombre": "Reporte fantasma", "reporte_id": "rep-nope"}, id="reporte inexistente"),
        pytest.param({"nombre": "Reporte vacío", "reporte_id": ""}, id="reporte vacío"),
        pytest.param({"nombre": "Sin reporte"}, id="sin reporte_id"),
    ],
)
def test_reporte_invalido_regresa_422_y_no_crea_el_espacio(client, cuerpo):
    antes = _totales()
    resp = client.post("/api/espacios", json=cuerpo, headers=como("u-laura"))
    assert resp.status_code == 422
    assert _totales() == antes


def test_cada_dueno_solo_abre_espacios_con_reportes_de_su_workspace(client):
    conn = get_conn()
    try:
        duenos = conn.execute("SELECT id AS workspace_id, dueno_id FROM workspaces").fetchall()
        reportes = conn.execute("SELECT id, workspace_id FROM reportes").fetchall()
    finally:
        conn.close()
    assert len(duenos) > 1, "los datos de ejemplo deben traer más de un workspace"

    for dueno in duenos:
        for reporte in reportes:
            esperado = 201 if reporte["workspace_id"] == dueno["workspace_id"] else 422
            resp = client.post(
                "/api/espacios",
                json={"nombre": "Prueba", "reporte_id": reporte["id"]},
                headers=como(dueno["dueno_id"]),
            )
            assert resp.status_code == esperado, f"{dueno['dueno_id']} con {reporte['id']}"


@pytest.mark.parametrize(
    "invitados, esperado",
    [
        pytest.param(["u-nadie"], 404, id="invitado inexistente"),
        pytest.param(["u-diego"], 422, id="invitado que es otro dueño"),
        pytest.param(["u-laura"], 422, id="la dueña se invita a sí misma"),
        pytest.param(["u-marta", "u-nadie"], 404, id="uno válido y uno inexistente"),
        pytest.param(["u-marta", "u-diego"], 422, id="uno válido y uno que no es cliente"),
        pytest.param(["u-diego", "u-nadie"], 404, id="uno que no es cliente y uno inexistente"),
        pytest.param(["u-nadie", "u-diego"], 404, id="uno inexistente y uno que no es cliente"),
    ],
)
def test_invitado_invalido_no_crea_nada(client, invitados, esperado):
    antes = _totales()
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Con invitado inválido", "reporte_id": "rep-001", "invitados": invitados},
        headers=como("u-laura"),
    )
    assert resp.status_code == esperado
    assert _totales() == antes


def test_ningun_usuario_que_no_sea_cliente_puede_ser_invitado(client):
    conn = get_conn()
    try:
        no_clientes = [f["id"] for f in conn.execute("SELECT id FROM usuarios WHERE tipo != 'cliente'")]
    finally:
        conn.close()
    assert no_clientes, "los datos de ejemplo deben traer usuarios que no son clientes"

    for usuario_id in no_clientes:
        resp = client.post(
            "/api/espacios",
            json={"nombre": "Prueba", "reporte_id": "rep-001", "invitados": [usuario_id]},
            headers=como("u-laura"),
        )
        assert resp.status_code == 422, usuario_id


def test_invitado_repetido_se_invita_una_sola_vez(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Repetido", "reporte_id": "rep-001", "invitados": ["u-marta", "u-marta"]},
        headers=como("u-laura"),
    )
    assert resp.status_code == 201

    detalle = client.get(f"/api/espacios/{resp.json()['id']}", headers=como("u-laura"))
    assert [i["id"] for i in detalle.json()["invitados"]] == ["u-marta"]


def test_espacio_sin_invitados_se_crea(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Sin invitados", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )
    assert resp.status_code == 201

    detalle = client.get(f"/api/espacios/{resp.json()['id']}", headers=como("u-laura"))
    assert detalle.json()["invitados"] == []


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
