import pytest

from app.db import get_conn


def _ver(client, reporte_id: str, usuario_id: str | None = None):
    """Pide el HTML de un reporte como lo hace el iframe: con el usuario en la URL."""
    params = {} if usuario_id is None else {"usuario_id": usuario_id}
    return client.get(f"/api/reportes/{reporte_id}/html", params=params)


def test_dueno_ve_reporte_de_su_workspace(client):
    resp = _ver(client, "rep-001", "u-laura")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")


def test_dueno_no_ve_reporte_de_otro_workspace(client):
    assert _ver(client, "rep-004", "u-laura").status_code == 403
    assert _ver(client, "rep-001", "u-diego").status_code == 403


def test_invitado_ve_el_reporte_de_su_espacio(client):
    resp = _ver(client, "rep-001", "u-marta")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")


def test_cliente_sin_invitaciones_no_ve_ningun_reporte(client):
    for reporte_id in ("rep-001", "rep-002", "rep-003", "rep-004", "rep-005"):
        assert _ver(client, reporte_id, "u-ruben").status_code == 403, reporte_id


def _reportes_por_cliente() -> tuple[dict[str, set[str]], set[str]]:
    """Lee directo de la base qué reportes usa cada cliente en sus espacios, y todos los reportes."""
    conn = get_conn()
    try:
        clientes = [f["id"] for f in conn.execute("SELECT id FROM usuarios WHERE tipo = 'cliente'")]
        reporte_de = {f["id"]: f["reporte_id"] for f in conn.execute("SELECT id, reporte_id FROM espacios")}
        invitaciones = conn.execute("SELECT usuario_id, espacio_id FROM espacio_invitados").fetchall()
        reportes = {f["id"] for f in conn.execute("SELECT id FROM reportes")}
    finally:
        conn.close()
    permitidos = {
        cliente: {reporte_de[i["espacio_id"]] for i in invitaciones if i["usuario_id"] == cliente}
        for cliente in clientes
    }
    return permitidos, reportes


def test_cada_cliente_ve_solo_los_reportes_de_sus_espacios(client):
    permitidos, reportes = _reportes_por_cliente()
    assert any(permitidos.values()), "los datos de ejemplo deben traer clientes con invitaciones"

    for cliente, suyos in permitidos.items():
        for reporte_id in reportes:
            esperado = 200 if reporte_id in suyos else 403
            assert _ver(client, reporte_id, cliente).status_code == esperado, f"{cliente} sobre {reporte_id}"


def test_espacio_con_reporte_de_otro_workspace_no_da_acceso(client):
    # Un espacio de Pepsi que apunta a un reporte de Grupo Modelo no debe abrirle ese reporte a su invitada.
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO espacios VALUES ('esp-cruzado', 'ws-pepsi', 'rep-004', 'Cruzado', 'abierto', "
            "'2024-09-01T10:00:00Z', NULL)"
        )
        conn.execute("INSERT INTO espacio_invitados VALUES ('esp-cruzado', 'u-marta', '2024-09-01T10:05:00Z')")
        conn.commit()
    finally:
        conn.close()

    assert _ver(client, "rep-004", "u-marta").status_code == 403
    assert _ver(client, "rep-004", "u-laura").status_code == 403


@pytest.mark.parametrize("usuario_id", [None, "", "u-nadie"])
def test_sin_usuario_valido_regresa_401(client, usuario_id):
    assert _ver(client, "rep-001", usuario_id).status_code == 401


def test_reporte_inexistente_regresa_404(client):
    assert _ver(client, "rep-nope", "u-laura").status_code == 404


def test_sin_usuario_valido_no_revela_si_el_reporte_existe(client):
    assert _ver(client, "rep-nope", "u-nadie").status_code == 401
