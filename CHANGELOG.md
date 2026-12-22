# Registro de cambios

Cambios hechos al proyecto a partir de la versión recibida. Cada entrada enlaza al pull request donde se hizo el cambio.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar]

### Corregido

- Un cliente al que quitan del espacio con la pantalla abierta deja de ver todo el espacio, también el reporte que ya tenía cargado: en su siguiente recarga de mensajes (10 segundos como máximo) la pantalla pasa a "No tienes acceso a este espacio". Antes solo se le borraban los mensajes. ([#20](https://github.com/danielramireze/dw-test/pull/20))
- La pantalla de un espacio se actualiza cuando el servidor rechaza una acción porque el espacio cambió desde otra sesión (`403`, `404` o `409`): si lo cerraron, pasa a cerrado; si cambiaron los invitados, se actualiza la lista. El mensaje del servidor sigue a la vista. Antes mostraba el error y seguía con los datos viejos hasta recargar la página. ([#20](https://github.com/danielramireze/dw-test/pull/20))
- Una petición que nunca responde se cancela a los 15 segundos y muestra "El servidor tardó demasiado en responder". Antes la sección de mensajes podía quedarse en "Cargando mensajes..." indefinidamente. ([#20](https://github.com/danielramireze/dw-test/pull/20))
- La columna derecha de un espacio mantiene su tercio del ancho. Antes se ensanchaba cuando el selector mostraba "No quedan clientes por invitar". ([#20](https://github.com/danielramireze/dw-test/pull/20))
- La base hace cumplir las llaves foráneas del esquema: rechaza una invitación, un mensaje o un espacio que apunte a algo que no existe. Antes SQLite las ignoraba, porque vienen apagadas y hay que activarlas en cada conexión. La API ya validaba antes de guardar; esto agrega la barrera de la propia base. ([#19](https://github.com/danielramireze/dw-test/pull/19))
- Los espacios con la misma fecha se listan del creado al último al creado primero. Antes, dos espacios abiertos en el mismo segundo salían en orden inverso, porque las fechas no guardan fracciones de segundo y no había desempate. En la lista de cerrados el desempate también es por orden de creación. ([#19](https://github.com/danielramireze/dw-test/pull/19))
- La cabecera de un espacio sin invitados dice "Pepsi · sin invitados". Antes decía "Pepsi con sin invitados". ([#18](https://github.com/danielramireze/dw-test/pull/18))
- El error al cargar un espacio se muestra con el estilo `.error`, como pide la especificación de la interfaz. Antes salía como un título normal. ([#18](https://github.com/danielramireze/dw-test/pull/18))
- Un valor dañado en la sesión guardada del navegador ya no deja la aplicación en blanco: se descarta y se muestra el login. Antes fallaba en cada recarga hasta borrar el valor a mano. ([#15](https://github.com/danielramireze/dw-test/pull/15))
- La sesión solo se cierra cuando el servidor responde `401` (el usuario ya no existe). Antes se cerraba con cualquier fallo, también por un corte de red momentáneo o un error del servidor. ([#15](https://github.com/danielramireze/dw-test/pull/15))
- Las pantallas de inicio se protegen por rol: un cliente que abre `/workspace` va a sus espacios y un dueño que abre `/espacios` va a su workspace. Antes veían la pantalla del otro rol con un error o con un texto que no les correspondía. ([#15](https://github.com/danielramireze/dw-test/pull/15))
- Un nombre de espacio formado solo por espacios se rechaza con `422`. Antes se creaba un espacio con el nombre vacío, porque la longitud se validaba antes de recortar los espacios. El formulario muestra "Escribe el nombre del espacio" sin enviar la petición. ([#14](https://github.com/danielramireze/dw-test/pull/14))
- Los errores que muestra el frontend ya no salen crudos ni en inglés. Un fallo de red se muestra como "No se pudo conectar con el servidor" (antes "Failed to fetch"); un `422` de validación muestra el mensaje del servidor por campo (antes "Unprocessable Entity"); y un error sin mensaje muestra un texto en español con el código. ([#11](https://github.com/danielramireze/dw-test/pull/11))
- Los ids se codifican al armar las URLs de la API en el frontend. Antes un id con `?` o `/` cambiaba la petición. ([#11](https://github.com/danielramireze/dw-test/pull/11))
- La pantalla del workspace muestra un mensaje de error con un botón "Reintentar" cuando falla la carga. Antes se quedaba en "Cargando tu workspace..." para siempre, por ejemplo si el servidor fallaba o si un cliente abría `/workspace`. ([#9](https://github.com/danielramireze/dw-test/pull/9))
- La lista de espacios cerrados se ordena por fecha de cierre, el más reciente primero, tanto para el dueño como para el cliente. Antes se ordenaba por fecha de creación. La lista de abiertos sigue ordenada por fecha de creación. ([#8](https://github.com/danielramireze/dw-test/pull/8))
- La métrica "Espacios abiertos" del workspace cuenta solo los espacios con estatus `abierto`. Antes contaba también los cerrados: Pepsi mostraba 7 con 4 abiertos. ([#7](https://github.com/danielramireze/dw-test/pull/7))
- Abrir un espacio valida el reporte y los invitados antes de guardar. El reporte debe ser del workspace del dueño (`422` si no); cada invitado debe existir (`404` si no) y ser cliente (`422` si no). Antes se aceptaba cualquier valor y el espacio se creaba, incluso con el reporte de otro workspace. Si algo es inválido, no se crea nada. ([#6](https://github.com/danielramireze/dw-test/pull/6))
- El HTML de un reporte solo se entrega al dueño del workspace del reporte o a un cliente invitado a un espacio que lo use. Antes lo recibía cualquiera, incluso con un usuario inexistente. Ahora responde `401` sin usuario válido, `404` si el reporte no existe y `403` sin permiso. ([#5](https://github.com/danielramireze/dw-test/pull/5))
- Un cliente solo lista los espacios donde está invitado. Antes veía los espacios de todos los workspaces, lo que rompía la regla central de `docs/reglas_negocio.md`. ([#2](https://github.com/danielramireze/dw-test/pull/2))
- El comando `pytest` que indica el README ya funciona. Antes fallaba con `ModuleNotFoundError: No module named 'app'` y solo servía `python -m pytest`. ([#3](https://github.com/danielramireze/dw-test/pull/3))
- El frontend arranca con `docker compose up --build`. Antes fallaba con `vite: Permission denied` porque la imagen copiaba el `node_modules` local. ([26ccc5a](https://github.com/danielramireze/dw-test/commit/26ccc5a))

### Cambiado

- Índice por usuario en la tabla de invitaciones. La lista de espacios de un cliente va directo a sus invitaciones en lugar de recorrer todos los espacios. Una base que ya existía lo recibe al reiniciar el backend. ([#19](https://github.com/danielramireze/dw-test/pull/19))
- El cliente HTTP del frontend acepta respuestas `204` sin cuerpo. Antes lanzaba un error al intentar leerlas como JSON; hace falta para quitar invitados (`DELETE /api/espacios/{id}/invitados/{usuario_id}`). ([#11](https://github.com/danielramireze/dw-test/pull/11))
- Cada prueba del backend usa una base temporal nueva, con los datos de ejemplo intactos. Antes todas compartían una base y el resultado dependía del orden de ejecución. ([#3](https://github.com/danielramireze/dw-test/pull/3))

### Agregado

- Pruebas de la base de datos: llaves foráneas activas, datos de ejemplo sin referencias rotas e índice por usuario en las invitaciones. Prueba del orden de las listas cuando varios espacios tienen la misma fecha. ([#19](https://github.com/danielramireze/dw-test/pull/19))
- Sección "Acciones del dueño" en la pantalla de un espacio, visible solo para el dueño del workspace y solo con el espacio abierto. ([#18](https://github.com/danielramireze/dw-test/pull/18))
- Invitar cliente: un selector con los clientes que todavía no están invitados y el botón "Invitar". El cliente invitado aparece en Participantes sin recargar la página y sale del selector. ([#18](https://github.com/danielramireze/dw-test/pull/18))
- Quitar a un cliente: botón "Quitar" junto a cada invitado, con confirmación. Al aceptar, el cliente sale de Participantes y vuelve a estar disponible en el selector. ([#18](https://github.com/danielramireze/dw-test/pull/18))
- Cerrar espacio: botón con confirmación. Al aceptar, la pantalla pasa a cerrado sin recargar: desaparecen la caja de mensajes y las acciones del dueño. ([#18](https://github.com/danielramireze/dw-test/pull/18))
- Si invitar, quitar o cerrar falla, se muestra el mensaje del servidor con el estilo `.error` y la acción se puede repetir. ([#18](https://github.com/danielramireze/dw-test/pull/18))
- Sección Mensajes en la pantalla de un espacio: lista del más antiguo al más reciente, con autor, empresa y hora local en formato `HH:mm`; los mensajes propios a la derecha y los de los demás a la izquierda. Se carga al entrar y se recarga cada 10 segundos. ([#17](https://github.com/danielramireze/dw-test/pull/17))
- Caja para escribir un mensaje. El mensaje enviado aparece sin esperar la recarga; si el envío falla se muestra el error del servidor y el texto se conserva. En un espacio cerrado la caja no se muestra. ([#17](https://github.com/danielramireze/dw-test/pull/17))
- Mensajes dentro de un espacio. `GET /api/espacios/{id}/mensajes` los lista del más antiguo al más reciente y `POST /api/espacios/{id}/mensajes` envía uno. Solo los participantes (el dueño del workspace y los invitados) leen y escriben; los demás reciben `403`. ([#16](https://github.com/danielramireze/dw-test/pull/16))
- No se puede escribir en un espacio cerrado (`409`); sus mensajes se siguen pudiendo leer. ([#16](https://github.com/danielramireze/dw-test/pull/16))
- Los mensajes de un cliente al que quitaron del espacio se conservan con su nombre, y si lo vuelven a invitar ve el historial completo. Lo confirmó la evaluadora. ([#16](https://github.com/danielramireze/dw-test/pull/16))
- Tabla `mensajes` en el esquema, con un índice por espacio y fecha de envío. Una base que ya existía la recibe al reiniciar el backend, sin perder datos. ([#16](https://github.com/danielramireze/dw-test/pull/16))
- Pruebas de mensajes: permisos de participantes y no participantes, orden, espacio cerrado, validación del texto, y quitar y volver a invitar a un cliente. ([#16](https://github.com/danielramireze/dw-test/pull/16))
- Pruebas del nombre al abrir un espacio: solo espacios, recorte de los extremos y límites de 1 y 80 caracteres. ([#14](https://github.com/danielramireze/dw-test/pull/14))
- Invitar a un cliente con `POST /api/espacios/{id}/invitados`. Solo lo puede hacer el dueño del workspace (`403` si no). El usuario debe existir (`404`) y ser cliente (`422`); un cliente ya invitado responde `409`. ([#13](https://github.com/danielramireze/dw-test/pull/13))
- Quitar a un cliente con `DELETE /api/espacios/{id}/invitados/{usuario_id}`, que responde `204` sin cuerpo. El cliente deja de ver el espacio y su reporte desde su siguiente petición. Quitar a quien no está invitado responde `404`. ([#13](https://github.com/danielramireze/dw-test/pull/13))
- En un espacio cerrado no se puede invitar ni quitar clientes: responde `409`. Lo confirmó la evaluadora; las reglas escritas no lo definían. ([#13](https://github.com/danielramireze/dw-test/pull/13))
- Endpoint de solo lectura `GET /api/espacios/{id}/invitables`: lista los clientes que todavía no están invitados al espacio (`id`, `nombre`, `empresa`), para el selector "Invitar cliente". Solo responde al dueño del espacio. No estaba en el contrato original; la evaluadora autorizó agregarlo. ([#13](https://github.com/danielramireze/dw-test/pull/13))
- Pruebas de invitar, quitar y listar invitables: permisos, validaciones, espacio cerrado y pérdida de acceso del cliente quitado. ([#13](https://github.com/danielramireze/dw-test/pull/13))
- Cerrar un espacio con `POST /api/espacios/{id}/cerrar`. Solo lo puede hacer el dueño del workspace (`403` para un cliente o para otro dueño). El estatus pasa a `cerrado`, se registra `cerrado_en` y responde con la misma forma que `GET /api/espacios/{id}`. Cerrar un espacio ya cerrado responde `409` y conserva la fecha de cierre original. ([#12](https://github.com/danielramireze/dw-test/pull/12))
- Pruebas de cerrar un espacio: permisos de dueño, cliente y dueño de otro workspace; espacio ya cerrado, inexistente o sin usuario válido; efecto en la métrica y en las listas de abiertos y cerrados. ([#12](https://github.com/danielramireze/dw-test/pull/12))
- Archivo `docs/hallazgos.csv` con los 31 defectos encontrados en el proyecto recibido, ordenados del más grave al menos grave. Cada fila indica dónde está, qué regla o documento incumple, por qué se le asignó esa gravedad, cómo se comprobó y si está corregido, con enlace al pull request. ([#10](https://github.com/danielramireze/dw-test/pull/10))
- Pruebas del orden de las listas de espacios: abiertos por fecha de creación y cerrados por fecha de cierre, para dueño y cliente. Las pruebas que ya existían comparaban conjuntos y no verificaban el orden. ([#8](https://github.com/danielramireze/dw-test/pull/8))
- Pruebas de la métrica de espacios abiertos: valor por dueño, coincidencia con la lista de abiertos y aumento al abrir un espacio. La prueba que ya existía no comprobaba nada porque no tenía `assert`. ([#7](https://github.com/danielramireze/dw-test/pull/7))
- Pruebas de las validaciones al abrir un espacio: reporte ajeno, inexistente, vacío o ausente; invitado inexistente o que no es cliente; invitado repetido y espacio sin invitados. ([#6](https://github.com/danielramireze/dw-test/pull/6))
- Pruebas del permiso para ver un reporte: dueño propio y ajeno, cliente invitado y no invitado, usuario ausente o inexistente y reporte inexistente. ([#5](https://github.com/danielramireze/dw-test/pull/5))
- Pruebas de la lista de espacios del cliente: cada cliente ve solo donde está invitado, un cliente sin invitaciones recibe lista vacía y un espacio nuevo solo lo lista su invitado. ([#2](https://github.com/danielramireze/dw-test/pull/2))

## [0.1.0] - 2026-12-21

Proyecto base tal como se recibió.
