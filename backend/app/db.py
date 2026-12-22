import os
import sqlite3
from pathlib import Path

from . import seed

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = os.environ.get("DATABASE_PATH", str(BASE_DIR.parent / "data" / "app.db"))


def get_conn() -> sqlite3.Connection:
    """Abre una conexión a la base de datos (SQLite)."""
    # check_same_thread=False: FastAPI resuelve dependencias y endpoints en hilos distintos.
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    # SQLite trae las llaves foráneas apagadas y el ajuste vale solo para esta conexión:
    # sin esto, los REFERENCES del esquema no se hacen cumplir.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Crea el esquema y carga datos de ejemplo si la base está vacía."""
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn()
    try:
        conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        total = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        if total == 0:
            seed.cargar(conn)
        conn.commit()
    finally:
        conn.close()


def db():
    """Dependencia de FastAPI: entrega una conexión y la cierra al terminar."""
    conn = get_conn()
    try:
        yield conn
    finally:
        conn.close()
