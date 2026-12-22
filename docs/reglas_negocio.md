# Reglas de negocio

Este documento es la fuente de verdad de cómo debe comportarse la plataforma. Si el código hace algo distinto, el código está mal.

## Conceptos

| Concepto | Definición |
| --- | --- |
| Usuario | Persona que entra a la plataforma. Es de tipo `dueno` o `cliente`. |
| Workspace | Área privada de un dueño. Cada dueño tiene exactamente un workspace. Los clientes no tienen workspace. |
| Reporte | Documento HTML que pertenece a un workspace. |
| Espacio | Lugar donde el dueño comparte **un** reporte con uno o más clientes y conversa con ellos. Pertenece a un workspace. |
| Invitado | Cliente al que el dueño dio acceso a un espacio. |
| Mensaje | Texto que un participante escribe dentro de un espacio. |

## Roles

| Regla | Dueño | Cliente |
| --- | --- | --- |
| Ver el workspace (métrica y listas) | Sí, solo el suyo | No. Responde `403`. |
| Ver un espacio | Sí, los de su workspace | Solo los espacios donde está invitado. Cualquier otro responde `403`. |
| Listar espacios | Los de su workspace | Solo aquellos donde está invitado |
| Ver el reporte de un espacio | Sí | Solo si está invitado a un espacio que use ese reporte |
| Abrir un espacio | Sí | No. Responde `403`. |

**Regla central: un cliente nunca ve información de un espacio al que no fue invitado.** Ni en listas, ni en detalle, ni en el reporte, ni en los mensajes. Un cliente puede ser cliente de varios dueños a la vez.

## Ya implementado

### Workspace

- La métrica principal es el número de espacios con estatus `abierto` del workspace.
- Lista de abiertos: ordenada por fecha de creación, el más reciente primero.
- Lista de cerrados: ordenada por fecha de cierre, el más reciente primero.

### Abrir un espacio

- Solo el dueño abre espacios, y solo en su workspace.
- `nombre` es obligatorio, entre 1 y 80 caracteres.
- `reporte_id` es obligatorio y el reporte debe pertenecer al workspace del dueño. Si no, `422`.
- `invitados` es opcional. Cada id debe corresponder a un usuario existente de tipo `cliente`. Si alguno no existe responde `404`; si alguno no es cliente responde `422`. En ambos casos no se crea nada.
- Un espacio nuevo siempre nace con estatus `abierto`.

### Detalle de un espacio

- Incluye el reporte, el dueño y la lista de invitados.
- Un espacio inexistente responde `404`. Un espacio al que el usuario no tiene acceso responde `403`.

## Por construir

### Mensajes

- Los participantes de un espacio son el dueño del workspace y los invitados. Solo ellos leen y escriben mensajes.
- Un usuario que no es participante recibe `403` al leer o escribir.
- Un mensaje tiene autor, texto y fecha de envío. Los mensajes se listan del más antiguo al más reciente.
- No se puede escribir en un espacio con estatus `cerrado`. Responde `409`.
- Los mensajes de un espacio cerrado se siguen pudiendo leer.

### Cerrar un espacio

- Solo el dueño del workspace cierra un espacio. Un cliente recibe `403`.
- Al cerrar, el estatus pasa a `cerrado` y se registra `cerrado_en`.
- Cerrar un espacio que ya está cerrado responde `409`.
- Un espacio cerrado deja de contar en la métrica de espacios abiertos y aparece en la lista de cerrados.

### Invitar y quitar clientes

- Solo el dueño del workspace invita o quita clientes. Un cliente recibe `403`.
- El usuario invitado debe existir (`404` si no) y ser de tipo `cliente` (`422` si no).
- Un cliente que ya está invitado no se invita dos veces. Responde `409`.
- Al quitar a un cliente, deja de ver el espacio, su reporte y sus mensajes de inmediato.
- Quitar a un cliente que no está invitado responde `404`.

### Contrato de la API por construir

Las rutas y formas de respuesta son fijas para que la evaluación sea comparable. El header `X-User-Id` aplica igual que en el resto de la API.

| Método y ruta | Cuerpo de entrada | Respuesta correcta |
| --- | --- | --- |
| `GET /api/espacios/{id}/mensajes` | ninguno | `200` con lista de mensajes: `{ id, texto, enviado_en, autor: { id, nombre, empresa } }` |
| `POST /api/espacios/{id}/mensajes` | `{ "texto": "..." }` | `201` con el mensaje creado, misma forma que arriba |
| `POST /api/espacios/{id}/cerrar` | ninguno | `200` con el espacio, misma forma que `GET /api/espacios/{id}` |
| `POST /api/espacios/{id}/invitados` | `{ "usuario_id": "..." }` | `201` con `{ id, nombre, empresa, invitado_en }` |
| `DELETE /api/espacios/{id}/invitados/{usuario_id}` | ninguno | `204` sin cuerpo |

## Códigos de respuesta

| Código | Cuándo |
| --- | --- |
| `200` | Consulta correcta |
| `201` | Recurso creado |
| `401` | Falta el header `X-User-Id` o el usuario no existe |
| `403` | El usuario existe pero no tiene permiso para esa acción o ese recurso |
| `404` | El recurso no existe |
| `409` | La acción contradice el estado actual (espacio cerrado, invitación repetida) |
| `422` | Datos de entrada inválidos |
