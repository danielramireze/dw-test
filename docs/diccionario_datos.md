# Diccionario de datos

Todas las fechas se guardan en UTC con formato ISO 8601, por ejemplo `2024-06-10T15:00:00Z`.

## usuarios

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| id | texto | sí | Identificador. Llave primaria. |
| nombre | texto | sí | Nombre completo. |
| email | texto | sí | Único en el sistema. |
| empresa | texto | sí | Empresa a la que pertenece. |
| tipo | `dueno` \| `cliente` | sí | Rol en la plataforma. |

## workspaces

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| id | texto | sí | Llave primaria. |
| nombre | texto | sí | Nombre visible del workspace. |
| dueno_id | texto | sí | Referencia a `usuarios.id`. Un dueño tiene un solo workspace. |

## reportes

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| id | texto | sí | Llave primaria. |
| workspace_id | texto | sí | Workspace al que pertenece el reporte. |
| titulo | texto | sí | Título visible. |
| archivo | texto | sí | Nombre del archivo HTML dentro de `backend/reportes/`. |

## espacios

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| id | texto | sí | Llave primaria. |
| workspace_id | texto | sí | Workspace dueño del espacio. |
| reporte_id | texto | sí | Reporte que se comparte. Debe pertenecer al mismo workspace. |
| nombre | texto | sí | Entre 1 y 80 caracteres. |
| estatus | `abierto` \| `cerrado` | sí | Estado del espacio. |
| creado_en | fecha | sí | Momento en que se abrió. |
| cerrado_en | fecha | no | Momento en que se cerró. Nulo mientras está abierto. |

## espacio_invitados

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| espacio_id | texto | sí | Referencia a `espacios.id`. |
| usuario_id | texto | sí | Referencia a `usuarios.id`. Debe ser de tipo `cliente`. |
| invitado_en | fecha | sí | Momento de la invitación. |

Llave primaria compuesta: (`espacio_id`, `usuario_id`).

## mensajes (por construir)

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| id | texto | sí | Llave primaria. |
| espacio_id | texto | sí | Referencia a `espacios.id`. |
| autor_id | texto | sí | Referencia a `usuarios.id`. Debe ser participante del espacio. |
| texto | texto | sí | Contenido del mensaje. |
| enviado_en | fecha | sí | Momento del envío. |

La tabla no existe todavía en `schema.sql`.
