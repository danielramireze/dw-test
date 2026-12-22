# Espacios

Plataforma donde un usuario (dueño de un workspace) comparte un reporte con sus clientes y platica con ellos sobre ese reporte dentro de un **espacio**.

Ejemplo: Pepsi tiene como cliente a Sabritas. Pepsi abre un espacio, elige el reporte de la campaña e invita a Sabritas. Dentro del espacio los dos ven el reporte y conversan.

## Estado del proyecto

Lo que ya existe:

- Login simulado (se elige un usuario, no hay contraseñas).
- Workspace del dueño: métrica de espacios abiertos, lista de espacios abiertos, lista de espacios cerrados y formulario para abrir un espacio nuevo.
- Vista del cliente: espacios a los que fue invitado.
- Detalle de un espacio: reporte embebido y lista de participantes.
- Mensajes dentro de un espacio, entre el dueño y los clientes invitados.
- Acciones del dueño en un espacio: invitar clientes, quitarlos y cerrar el espacio.
- Pruebas de backend con pytest.

Los mensajes y las acciones del dueño eran la parte por construir. Sus reglas están en `docs/reglas_negocio.md` (sección "Por construir") y la pantalla, en `docs/especificacion_ui.md`.

## Entrega de la prueba

| Qué | Dónde |
| --- | --- |
| Defectos encontrados, del más grave al menos grave | `docs/hallazgos.csv` |
| Pruebas automáticas | `backend/tests/` |
| Decisiones tomadas, preguntas hechas a la evaluadora y límites conocidos | `docs/decisiones.md` |
| Historial de cambios, con el pull request de cada uno | `CHANGELOG.md` |

## Stack

| Capa | Tecnología |
| --- | --- |
| Front | React 18, TypeScript, Vite, react-router |
| Back | Python 3.12, FastAPI, SQLite (módulo `sqlite3` de la librería estándar) |
| Pruebas | pytest + TestClient de FastAPI |

## Cómo correrlo

### Opción A: Docker

Requiere Docker Desktop.

```bash
docker compose up --build
```

- Front: http://localhost:5173
- Back: http://localhost:8000 (documentación interactiva en http://localhost:8000/docs)

Si alguno de esos puertos ya está ocupado en tu máquina, cámbialos con variables de entorno:

```bash
BACKEND_PORT=8001 FRONTEND_PORT=5174 docker compose up --build
```

En PowerShell: `$env:BACKEND_PORT=8001; $env:FRONTEND_PORT=5174; docker compose up --build`.

La base de datos se crea sola en el primer arranque con datos de ejemplo. Para reiniciarla desde cero:

```bash
docker compose down -v
```

### Opción B: local sin Docker

Requiere Python 3.12 o superior y Node 20 o superior.

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend, en otra terminal:

```bash
cd frontend
npm install
npm run dev
```

El front corre en http://localhost:5173 y redirige las llamadas a `/api` hacia el back en el puerto 8000.

Para reiniciar la base de datos local, borra la carpeta `backend/data/`.

### Pruebas

```bash
cd backend
pytest
```

Verificación de tipos del front:

```bash
cd frontend
npm run typecheck
```

## Estructura

```
backend/
  app/
    main.py          # arranque de FastAPI y registro de routers
    db.py            # conexión SQLite e inicialización
    schema.sql       # esquema de tablas
    seed.py          # datos de ejemplo
    auth.py          # autenticación simulada (header X-User-Id)
    routers/
      usuarios.py    # GET /api/usuarios, GET /api/me
      workspace.py   # GET /api/workspace
      espacios.py    # GET/POST /api/espacios, GET /api/espacios/{id},
                     # POST /api/espacios/{id}/cerrar,
                     # GET /api/espacios/{id}/invitables,
                     # POST /api/espacios/{id}/invitados,
                     # DELETE /api/espacios/{id}/invitados/{usuario_id}
      mensajes.py    # GET/POST /api/espacios/{id}/mensajes
      reportes.py    # GET /api/reportes, GET /api/reportes/{id}/html
  reportes/          # archivos HTML de los reportes
  tests/             # una base temporal nueva por prueba (conftest.py)
frontend/
  src/
    api.ts           # cliente HTTP
    types.ts         # tipos compartidos con el back
    App.tsx          # sesión y rutas
    pages/           # Login, Workspace, MisEspacios, Espacio
    components/      # Layout, ListaEspacios, NuevoEspacio, Mensajes, AccionesDueno
docs/
  reglas_negocio.md
  diccionario_datos.md
  especificacion_ui.md
  hallazgos.csv      # defectos encontrados en el proyecto recibido
  decisiones.md      # decisiones tomadas durante la prueba
CHANGELOG.md
```

## Autenticación

No hay login real. El front guarda el usuario elegido y manda su id en el header `X-User-Id` en cada llamada. El back confía en ese header. Los usuarios disponibles están en `backend/app/seed.py`.
