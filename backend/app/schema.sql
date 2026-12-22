-- Esquema de la plataforma de espacios. Ver docs/diccionario_datos.md
CREATE TABLE IF NOT EXISTS usuarios (
    id      TEXT PRIMARY KEY,
    nombre  TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE,
    empresa TEXT NOT NULL,
    tipo    TEXT NOT NULL CHECK (tipo IN ('dueno', 'cliente'))
);

CREATE TABLE IF NOT EXISTS workspaces (
    id       TEXT PRIMARY KEY,
    nombre   TEXT NOT NULL,
    dueno_id TEXT NOT NULL UNIQUE REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS reportes (
    id           TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id),
    titulo       TEXT NOT NULL,
    archivo      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS espacios (
    id           TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id),
    reporte_id   TEXT NOT NULL REFERENCES reportes(id),
    nombre       TEXT NOT NULL,
    estatus      TEXT NOT NULL CHECK (estatus IN ('abierto', 'cerrado')),
    creado_en    TEXT NOT NULL,
    cerrado_en   TEXT
);

CREATE TABLE IF NOT EXISTS espacio_invitados (
    espacio_id  TEXT NOT NULL REFERENCES espacios(id),
    usuario_id  TEXT NOT NULL REFERENCES usuarios(id),
    invitado_en TEXT NOT NULL,
    PRIMARY KEY (espacio_id, usuario_id)
);

-- La lista de espacios de un cliente parte de sus invitaciones; la llave primaria empieza por espacio_id y no sirve para eso.
CREATE INDEX IF NOT EXISTS idx_invitados_usuario ON espacio_invitados (usuario_id, espacio_id);

CREATE TABLE IF NOT EXISTS mensajes (
    id         TEXT PRIMARY KEY,
    espacio_id TEXT NOT NULL REFERENCES espacios(id),
    autor_id   TEXT NOT NULL REFERENCES usuarios(id),
    texto      TEXT NOT NULL,
    enviado_en TEXT NOT NULL
);

-- Los mensajes siempre se consultan por espacio y en orden de envío.
CREATE INDEX IF NOT EXISTS idx_mensajes_espacio ON mensajes (espacio_id, enviado_en);
