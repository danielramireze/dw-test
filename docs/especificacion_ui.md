# Especificación de interfaz: pantalla de espacio

Esta especificación cubre lo que falta por construir en `frontend/src/pages/Espacio.tsx`. Se debe respetar tal como está descrita. Si algo no está definido aquí, pregúntalo; no lo decidas por tu cuenta sin avisar.

## Layout

La pantalla ya tiene dos columnas: el reporte a la izquierda (dos tercios) y una columna derecha (un tercio) con la tarjeta "Conversación". Todo lo nuevo va en esa columna derecha, en este orden de arriba hacia abajo:

1. Sección **Participantes** (ya existe).
2. Sección **Mensajes**.
3. Caja para escribir un mensaje.
4. Sección **Acciones del dueño** (solo visible para el dueño).

Se usan los estilos ya definidos en `styles.css` (tarjetas, botones `.btn` y `.btn.secundario`, textos `.vacio`, `.error`, `.cargando`). No se agregan librerías de componentes ni de estilos.

## Sección Mensajes

- Lista de mensajes del más antiguo arriba al más reciente abajo.
- Cada mensaje muestra: nombre del autor en negritas, empresa, hora en formato `HH:mm` y el texto.
- Los mensajes del usuario en sesión se alinean a la derecha; los de los demás, a la izquierda.
- Estado vacío: el texto "Todavía no hay mensajes en este espacio." con el estilo `.vacio`.
- Estado de carga: el texto "Cargando mensajes..." con el estilo `.cargando`.
- Estado de error: el mensaje del servidor con el estilo `.error` y un botón "Reintentar".
- Al entrar a la pantalla se cargan los mensajes. Después se recargan cada 10 segundos mientras la pantalla está abierta. No se usan WebSockets.

## Caja para escribir

- Un campo de texto de una línea y un botón "Enviar".
- El botón está deshabilitado mientras el campo está vacío y mientras se está enviando.
- Al enviar con éxito el campo se vacía y el mensaje aparece en la lista sin esperar la siguiente recarga.
- Si el envío falla se muestra el mensaje del servidor con el estilo `.error` y el texto escrito se conserva.
- Si el espacio está cerrado, la caja no se muestra. En su lugar aparece el texto "Este espacio está cerrado. Ya no se pueden enviar mensajes." con el estilo `.vacio`.

## Sección Acciones del dueño

Visible solo cuando el usuario en sesión es el dueño del workspace.

**Invitar cliente**

- Un selector con los clientes que todavía no están invitados al espacio y un botón "Invitar".
- Al invitar con éxito el cliente aparece en Participantes sin recargar la página.
- Si falla se muestra el mensaje del servidor con el estilo `.error`.

**Quitar cliente**

- En la lista de Participantes, cada invitado tiene un botón "Quitar" a la derecha. El dueño no tiene ese botón.
- Antes de quitar se pide confirmación con el diálogo nativo del navegador: "¿Quitar a {nombre} del espacio?".
- Al quitar con éxito el cliente desaparece de Participantes sin recargar la página.

**Cerrar espacio**

- Un botón "Cerrar espacio" con el estilo `.btn.secundario`. Solo se muestra si el espacio está abierto.
- Antes de cerrar se pide confirmación con el diálogo nativo del navegador: "¿Cerrar este espacio? Ya no se podrán enviar mensajes."
- Al cerrar con éxito la cabecera cambia a "ESPACIO · CERRADO", la caja de escribir desaparece y aparece el texto de espacio cerrado.

## Vista del cliente

El cliente ve Participantes, Mensajes y la caja para escribir. No ve la sección Acciones del dueño ni los botones "Quitar".

## Manejo de errores en toda la pantalla

- `403` al cargar el espacio: ya está resuelto, muestra "No tienes acceso a este espacio".
- Fallo de red en cualquier acción: mensaje con el estilo `.error`, nunca una pantalla en blanco ni un "Cargando..." infinito.
