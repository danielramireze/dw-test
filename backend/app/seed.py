"""Datos de ejemplo. Se cargan una sola vez, cuando la base está vacía."""
import sqlite3

USUARIOS = [
    # id, nombre, email, empresa, tipo
    ("u-laura", "Laura Méndez", "laura.mendez@pepsi.example", "Pepsi", "dueno"),
    ("u-diego", "Diego Ramos", "diego.ramos@modelo.example", "Grupo Modelo", "dueno"),
    ("u-marta", "Marta Solís", "marta.solis@sabritas.example", "Sabritas", "cliente"),
    ("u-carlos", "Carlos Ibarra", "carlos.ibarra@gamesa.example", "Gamesa", "cliente"),
    ("u-sofia", "Sofía Trejo", "sofia.trejo@oxxo.example", "OXXO", "cliente"),
    ("u-elena", "Elena Paz", "elena.paz@soriana.example", "Soriana", "cliente"),
    ("u-ruben", "Rubén Ortega", "ruben.ortega@walmart.example", "Walmart", "cliente"),
]

WORKSPACES = [
    # id, nombre, dueno_id
    ("ws-pepsi", "Pepsi México", "u-laura"),
    ("ws-modelo", "Grupo Modelo", "u-diego"),
]

REPORTES = [
    # id, workspace_id, titulo, archivo
    ("rep-001", "ws-pepsi", "Sabritas Food Pairing - Valle de México - 2024-06", "rep-001.html"),
    ("rep-002", "ws-pepsi", "Pepsi Verano - Monterrey - 2024-07", "rep-002.html"),
    ("rep-003", "ws-pepsi", "Gamesa Regreso a Clases - Guadalajara - 2024-08", "rep-003.html"),
    ("rep-004", "ws-modelo", "Corona Sunsets - Cancún - 2024-06", "rep-004.html"),
    ("rep-005", "ws-modelo", "Victoria - Puebla - 2024-05", "rep-005.html"),
]

ESPACIOS = [
    # id, workspace_id, reporte_id, nombre, estatus, creado_en, cerrado_en
    ("esp-001", "ws-pepsi", "rep-001", "Sabritas Food Pairing VM", "abierto", "2024-06-10T15:00:00Z", None),
    ("esp-002", "ws-pepsi", "rep-002", "Pepsi Verano MTY", "abierto", "2024-07-02T16:30:00Z", None),
    ("esp-003", "ws-pepsi", "rep-003", "Gamesa Regreso a Clases GDL", "abierto", "2024-08-15T14:00:00Z", None),
    ("esp-004", "ws-pepsi", "rep-001", "Sabritas revision Q2", "abierto", "2024-05-20T17:00:00Z", None),
    ("esp-005", "ws-pepsi", "rep-001", "Sabritas Q1", "cerrado", "2024-02-01T15:00:00Z", "2024-04-30T18:00:00Z"),
    ("esp-006", "ws-pepsi", "rep-002", "Pepsi Primavera MTY", "cerrado", "2024-03-15T15:00:00Z", "2024-04-10T12:00:00Z"),
    ("esp-007", "ws-pepsi", "rep-003", "Gamesa cierre 2023", "cerrado", "2023-12-01T15:00:00Z", "2024-05-15T09:00:00Z"),
    ("esp-008", "ws-modelo", "rep-004", "Corona Sunsets CUN", "abierto", "2024-06-20T15:00:00Z", None),
    ("esp-009", "ws-modelo", "rep-005", "Victoria Puebla", "abierto", "2024-05-25T15:00:00Z", None),
    ("esp-010", "ws-modelo", "rep-004", "Corona pretemporada", "cerrado", "2024-04-01T15:00:00Z", "2024-05-01T15:00:00Z"),
]

INVITADOS = [
    # espacio_id, usuario_id, invitado_en
    ("esp-001", "u-marta", "2024-06-10T15:05:00Z"),
    ("esp-002", "u-sofia", "2024-07-02T16:35:00Z"),
    ("esp-003", "u-carlos", "2024-08-15T14:05:00Z"),
    ("esp-003", "u-sofia", "2024-08-16T10:00:00Z"),
    ("esp-004", "u-marta", "2024-05-20T17:05:00Z"),
    ("esp-005", "u-marta", "2024-02-01T15:05:00Z"),
    ("esp-006", "u-sofia", "2024-03-15T15:05:00Z"),
    ("esp-007", "u-carlos", "2023-12-01T15:05:00Z"),
    ("esp-008", "u-sofia", "2024-06-20T15:05:00Z"),
    ("esp-009", "u-elena", "2024-05-25T15:05:00Z"),
    ("esp-010", "u-elena", "2024-04-01T15:05:00Z"),
]


def cargar(conn: sqlite3.Connection) -> None:
    conn.executemany("INSERT INTO usuarios VALUES (?, ?, ?, ?, ?)", USUARIOS)
    conn.executemany("INSERT INTO workspaces VALUES (?, ?, ?)", WORKSPACES)
    conn.executemany("INSERT INTO reportes VALUES (?, ?, ?, ?)", REPORTES)
    conn.executemany("INSERT INTO espacios VALUES (?, ?, ?, ?, ?, ?, ?)", ESPACIOS)
    conn.executemany("INSERT INTO espacio_invitados VALUES (?, ?, ?)", INVITADOS)
