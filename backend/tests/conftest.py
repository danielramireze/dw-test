import os
import tempfile
from pathlib import Path

import pytest

# La base de pruebas se crea en una carpeta temporal para no tocar data/app.db
_TMP = Path(tempfile.mkdtemp(prefix="espacios-test-"))
os.environ["DATABASE_PATH"] = str(_TMP / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def como(usuario_id: str) -> dict:
    """Headers para actuar como un usuario del seed."""
    return {"X-User-Id": usuario_id}
