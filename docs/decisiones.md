# Decisiones de la entrega

Este documento reúne lo que se decidió durante la prueba y no estaba definido en los documentos recibidos. La especificación pide no decidir sin avisar: este es el aviso. Cualquiera de estas decisiones se puede cambiar.

## Dónde está cada entregable

| Entregable | Dónde |
| --- | --- |
| Archivo de hallazgos | `docs/hallazgos.csv` (34 defectos, del más grave al menos grave) |
| Pruebas automáticas | `backend/tests/` (se corren con `pytest` desde `backend/`) |
| Mensajes, cerrar un espacio, invitar y quitar clientes | API en `backend/app/routers/`; pantalla en `frontend/src/pages/Espacio.tsx` y `frontend/src/components/` |
| Historial de cambios | `CHANGELOG.md`, con el enlace al pull request de cada cambio |

## Preguntas hechas a la evaluadora

Se enviaron por correo el 22 de diciembre de 2026. Así se aplicó cada respuesta:

| Pregunta | Respuesta | Cómo se aplicó |
| --- | --- | --- |
| ¿Se puede invitar o quitar clientes en un espacio cerrado? | No. La API responde `409`; en la interfaz las acciones se deshabilitan o no se muestran. | `POST` y `DELETE` de invitados responden `409` si el espacio está cerrado. La pantalla no muestra las acciones del dueño ni los botones "Quitar". |
| Al quitar a un cliente, ¿se conservan sus mensajes? Si lo reinvitan, ¿ve el historial? | Se conservan con su nombre. Al reinvitarlo ve el historial completo. | Quitar a un cliente solo borra su invitación. La lista de mensajes no depende de la fecha de invitación. |
| ¿De dónde sale la lista del selector "Invitar cliente"? | Se puede agregar un endpoint de solo lectura, sin cambiar los contratos existentes. | Ver "Endpoint agregado". |
| ¿En qué formato va la hora de un mensaje? | 24 horas (`HH:mm`), hora local del navegador. La base guarda UTC. | La conversión se hace solo al mostrar, en `frontend/src/components/Mensajes.tsx`. |
| ¿Se pueden agregar clases a `styles.css`? | Sí, con las variables y convenciones existentes; sin librerías. | Las clases nuevas usan solo variables que ya existían. No se agregó ninguna dependencia. |

## Endpoint agregado

`GET /api/espacios/{id}/invitables` devuelve los clientes que todavía no están invitados al espacio, para el selector "Invitar cliente".

- Solo responde al dueño del workspace del espacio (`403` a los demás, `404` si el espacio no existe).
- Responde `200` con una lista de `{ "id", "nombre", "empresa" }`, ordenada por nombre.
- Es de solo lectura y no cambia ninguna ruta ni respuesta que ya existía.

Se prefirió a reutilizar `GET /api/usuarios` porque esa ruta incluye a los ya invitados, a los dueños y el correo de cada usuario; con una ruta propia el filtro se hace en una sola consulta y la pantalla recibe solo lo que necesita.

## Decisiones tomadas sin preguntar

Estos puntos no están definidos en los documentos y no se preguntaron. Se eligió la opción más conservadora y se deja escrito aquí.

### API

| Tema | Decisión | Motivo |
| --- | --- | --- |
| Longitud de un mensaje | Entre 1 y 4000 caracteres; fuera de eso, `422`. | Un límite amplio, del orden del de las aplicaciones de mensajería, evita guardar textos sin tope. |
| Mensaje vacío o de solo espacios | `422`. El texto se guarda sin los espacios de los extremos. | Es la misma regla que el nombre de un espacio. |
| Petición que incumple varias reglas | El orden es `401`, `404` del espacio, `403`, `422` del cuerpo, `409` de espacio cerrado, `404` o `422` del usuario y `409` de ya invitado. | Primero quién es el usuario y si puede actuar; después, si los datos son válidos. Así quien no tiene permiso no recibe detalles de validación. |
| "Deja de ver de inmediato" al quitar a un cliente | Su siguiente petición al espacio, a sus mensajes o a su reporte responde `403`. | No hay conexión en tiempo real: la especificación descarta WebSockets. |
| Reporte de un espacio cerrado | El invitado lo sigue viendo. | Un espacio cerrado se sigue pudiendo leer. |
| HTML de un reporte sin usuario | Sin `usuario_id` o con un usuario que no existe responde `401`; antes respondía `422` o entregaba el reporte. | Es el código que la tabla de respuestas asigna a un usuario ausente o inexistente. |
| Reportes que ve un dueño | Solo los de su workspace. | La tabla de roles dice "Sí" sin aclararlo; un dueño no debe ver reportes de otro workspace. |
| `reporte_id` que no existe al abrir un espacio | `422`. | Lo dice la regla de abrir un espacio, aunque la tabla general sugeriría `404`. |
| Invitado repetido al abrir un espacio | Se invita una sola vez, sin error. | Es lo que ya hacía el proyecto. |
| Espacios con la misma fecha | Va primero el creado al último, también en la lista de cerrados. | Las fechas no guardan fracciones de segundo y su formato está fijado por el contrato. |

### Pantalla

| Tema | Decisión |
| --- | --- |
| Textos que la especificación no define | Campo de mensaje: "Escribe un mensaje". Selector: "Selecciona un cliente" y, cuando no queda ninguno, "No quedan clientes por invitar". Cada opción se muestra como "Nombre · Empresa". Subtítulo "Invitar cliente" sobre el selector. Fallo de red: "No se pudo conectar con el servidor". Petición sin respuesta: "El servidor tardó demasiado en responder". |
| Acciones del dueño en un espacio cerrado | No se muestran (la respuesta de la evaluadora permitía deshabilitarlas u ocultarlas). |
| Error al quitar a un cliente o al cerrar | Se muestra el mensaje del servidor con `.error`, igual que la especificación pide para invitar. |
| Falla la carga del selector de clientes | Error con `.error` y un botón "Reintentar"; el resto de la pantalla sigue funcionando. |
| Falla una recarga automática de mensajes | Se conserva la lista ya cargada y se muestra el error con "Reintentar". |
| Petición que nunca responde | A los 15 segundos se cancela y se muestra el error, para que nada se quede en "Cargando..." indefinidamente. |
| El servidor rechaza una acción porque el espacio cambió desde otra sesión (`403`, `404` o `409`) | Se muestra el mensaje del servidor y la pantalla vuelve a leer el espacio: si se cerró, pasa a cerrado; si cambiaron los invitados, se actualiza la lista; si el usuario ya no participa, deja de ver todo el espacio, también el reporte que ya tenía cargado. |
| Botón "Enviar" | También está deshabilitado si el campo solo tiene espacios, y el campo no admite más de 4000 caracteres. |
| Lista de mensajes larga | Tiene una altura máxima y se desplaza dentro de la tarjeta; al cargar queda en el mensaje más reciente. |
| Confirmaciones | Usan `window.confirm`, el diálogo nativo que pide la especificación. |

## Cómo leer el archivo de hallazgos

- **Gravedad.** Crítica: rompe la regla central (quién ve qué). Alta: incumple una regla de negocio con efecto en los datos o en lo que ve el usuario. Media: incumple una regla o un documento con efecto acotado, o afecta a las pruebas o al arranque del proyecto. Baja: caso límite, texto o buena práctica.
- **"Graves".** Se tomaron como graves las críticas y las altas. Están corregidas todas, y también todas las medias.
- **Sin corregir.** Quedan 10 hallazgos, todos de gravedad baja. La columna "Corrección" indica qué se sugiere para cada uno.
- **"Navegador simulado".** El proyecto no trae pruebas de frontend y no se agregó un corredor de pruebas para no cambiar el stack. Las comprobaciones de pantalla se hicieron a mano en Chrome y en un navegador simulado fuera del repositorio; no se pueden repetir con un comando.

## Límites conocidos

- **Cambios hechos desde otra sesión.** La pantalla de un espacio recarga sola los mensajes cada 10 segundos, y nada más. Que a un cliente lo quitaron se refleja en esa recarga (10 segundos como máximo). Que el espacio se cerró o que cambiaron sus invitados se refleja cuando el usuario intenta una acción o recarga la página.
- **Espacios cerrados en el mismo segundo.** Se ordenan por creación, no por cuál se cerró al final (ver "Espacios con la misma fecha").

## Documentos recibidos

`docs/reglas_negocio.md`, `docs/especificacion_ui.md` y `docs/diccionario_datos.md` no se modificaron. Por eso `docs/diccionario_datos.md` todavía dice que la tabla `mensajes` no existe: ya está en `backend/app/schema.sql`, con las columnas que describe el diccionario y un índice por espacio y fecha de envío.
