# Registro de cambios

Cambios hechos al proyecto a partir de la versión recibida. Cada entrada enlaza al pull request donde se hizo el cambio.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar]

### Corregido

- Un cliente solo lista los espacios donde está invitado. Antes veía los espacios de todos los workspaces, lo que rompía la regla central de `docs/reglas_negocio.md`. ([#2](https://github.com/danielramireze/dw-test/pull/2))
- El comando `pytest` que indica el README ya funciona. Antes fallaba con `ModuleNotFoundError: No module named 'app'` y solo servía `python -m pytest`. ([#3](https://github.com/danielramireze/dw-test/pull/3))
- El frontend arranca con `docker compose up --build`. Antes fallaba con `vite: Permission denied` porque la imagen copiaba el `node_modules` local. ([26ccc5a](https://github.com/danielramireze/dw-test/commit/26ccc5a))

### Cambiado

- Cada prueba del backend usa una base temporal nueva, con los datos de ejemplo intactos. Antes todas compartían una base y el resultado dependía del orden de ejecución. ([#3](https://github.com/danielramireze/dw-test/pull/3))

### Agregado

- Pruebas de la lista de espacios del cliente: cada cliente ve solo donde está invitado, un cliente sin invitaciones recibe lista vacía y un espacio nuevo solo lo lista su invitado. ([#2](https://github.com/danielramireze/dw-test/pull/2))

## [0.1.0] - 2026-12-21

Proyecto base tal como se recibió.
