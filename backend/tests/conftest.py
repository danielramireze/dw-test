import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

# La base de pruebas se crea en una carpeta temporal para no tocar data/app.db
_TMP = Path(tempfile.mkdtemp(prefix="espacios-test-"))
os.environ["DATABASE_PATH"] = str(_TMP / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    # Cada prueba arranca con una base nueva y los datos de ejemplo intactos,
    # para que lo que una prueba crea o cambia no afecte a las demás.
    monkeypatch.setattr(db, "DATABASE_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as c:
        yield c


def como(usuario_id: str) -> dict:
    """Headers para actuar como un usuario del seed."""
    return {"X-User-Id": usuario_id}


def es_de_ahora(fecha: str, inicio: datetime) -> bool:
    """Comprueba que una fecha devuelta por la API (UTC, sin fracciones de segundo) cae entre `inicio` y este momento."""
    valor = datetime.strptime(fecha, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return inicio.replace(microsecond=0) <= valor <= datetime.now(timezone.utc) + timedelta(seconds=1)
