import type {
  Cliente,
  EspacioDetalle,
  EspacioResumen,
  EstatusEspacio,
  Invitado,
  Mensaje,
  Reporte,
  Usuario,
  Workspace,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** Arma el texto de un error a partir del cuerpo de la respuesta; null si el cuerpo no trae un mensaje. */
function mensajeDelServidor(cuerpo: unknown): string | null {
  const detalle = (cuerpo as { detail?: unknown } | null)?.detail;
  if (typeof detalle === "string" && detalle) return detalle;
  // En los 422 de validación FastAPI manda una lista con un elemento por campo inválido, por ejemplo:
  //   [{ loc: ["body", "nombre"], msg: "Field required" }, { loc: ["body", "reporte_id"], msg: "Field required" }]
  if (Array.isArray(detalle)) {
    const partes = detalle
      // filter: se queda solo con los elementos que traen un texto en `msg`; los demás no se pueden mostrar.
      .filter((d): d is { msg: string; loc?: unknown[] } => typeof d?.msg === "string")
      // map: convierte cada elemento en un texto "campo: mensaje".
      .map((d) => {
        // `loc` es la ruta al campo inválido. filter le quita "body", que solo dice que el dato venía
        // en el cuerpo de la petición; join une lo que queda con puntos: ["body", "nombre"] -> "nombre".
        const campo = Array.isArray(d.loc) ? d.loc.filter((p) => p !== "body").join(".") : "";
        return campo ? `${campo}: ${d.msg}` : d.msg;
      });
    // join: une los textos de todos los campos en uno solo: "nombre: Field required; reporte_id: Field required".
    if (partes.length > 0) return partes.join("; ");
  }
  return null;
}

/**
 * El servidor rechazó la acción porque el espacio cambió desde que se cargó la pantalla: se cerró (409),
 * cambió quién participa (403, 404 o 409) o el usuario perdió el acceso (403). La pantalla quedó vieja.
 */
export function pantallaDesactualizada(e: unknown): boolean {
  return e instanceof ApiError && (e.status === 403 || e.status === 404 || e.status === 409);
}

// Una conexión que se queda colgada no falla nunca por sí sola: pasado este tiempo se cancela la petición,
// para que la pantalla muestre un error en lugar de quedarse cargando.
const TIEMPO_LIMITE_MS = 15_000;
const TARDO_DEMASIADO = "El servidor tardó demasiado en responder";

async function request<T>(path: string, usuarioId: string | null, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", ...(init.headers as Record<string, string>) };
  if (usuarioId) headers["X-User-Id"] = usuarioId;
  const limite = new AbortController();
  const reloj = setTimeout(() => limite.abort(), TIEMPO_LIMITE_MS);
  try {
    let resp: Response;
    try {
      resp = await fetch(path, { ...init, headers, signal: limite.signal });
    } catch {
      // Sin respuesta del servidor: se usa status 0 para distinguirlo de un error HTTP.
      throw new ApiError(0, limite.signal.aborted ? TARDO_DEMASIADO : "No se pudo conectar con el servidor");
    }
    if (!resp.ok) {
      let mensaje: string | null = null;
      try {
        mensaje = mensajeDelServidor(await resp.json());
      } catch {
        /* sin cuerpo JSON */
      }
      throw new ApiError(resp.status, mensaje ?? `El servidor respondió con un error (${resp.status})`);
    }
    // 204 no trae cuerpo; leerlo como JSON lanzaría un error.
    if (resp.status === 204) return undefined as T;
    try {
      return (await resp.json()) as T;
    } catch {
      if (limite.signal.aborted) throw new ApiError(0, TARDO_DEMASIADO);
      throw new ApiError(resp.status, "El servidor envió una respuesta que no se pudo leer");
    }
  } finally {
    clearTimeout(reloj);
  }
}

export const api = {
  usuarios: () => request<Usuario[]>("/api/usuarios", null),
  me: (usuarioId: string) => request<Usuario>("/api/me", usuarioId),
  workspace: (usuarioId: string) => request<Workspace>("/api/workspace", usuarioId),
  espacios: (usuarioId: string, estatus: EstatusEspacio) =>
    request<EspacioResumen[]>(`/api/espacios?estatus=${estatus}`, usuarioId),
  espacio: (usuarioId: string, id: string) => request<EspacioDetalle>(`/api/espacios/${encodeURIComponent(id)}`, usuarioId),
  reportes: (usuarioId: string) => request<Reporte[]>("/api/reportes", usuarioId),
  crearEspacio: (usuarioId: string, datos: { nombre: string; reporte_id: string; invitados: string[] }) =>
    request<EspacioResumen>("/api/espacios", usuarioId, { method: "POST", body: JSON.stringify(datos) }),
  cerrarEspacio: (usuarioId: string, espacioId: string) =>
    request<EspacioDetalle>(`/api/espacios/${encodeURIComponent(espacioId)}/cerrar`, usuarioId, { method: "POST" }),
  invitables: (usuarioId: string, espacioId: string) =>
    request<Cliente[]>(`/api/espacios/${encodeURIComponent(espacioId)}/invitables`, usuarioId),
  invitar: (usuarioId: string, espacioId: string, clienteId: string) =>
    request<Invitado>(`/api/espacios/${encodeURIComponent(espacioId)}/invitados`, usuarioId, {
      method: "POST",
      body: JSON.stringify({ usuario_id: clienteId }),
    }),
  quitarInvitado: (usuarioId: string, espacioId: string, clienteId: string) =>
    request<void>(
      `/api/espacios/${encodeURIComponent(espacioId)}/invitados/${encodeURIComponent(clienteId)}`,
      usuarioId,
      { method: "DELETE" },
    ),
  mensajes: (usuarioId: string, espacioId: string) =>
    request<Mensaje[]>(`/api/espacios/${encodeURIComponent(espacioId)}/mensajes`, usuarioId),
  enviarMensaje: (usuarioId: string, espacioId: string, texto: string) =>
    request<Mensaje>(`/api/espacios/${encodeURIComponent(espacioId)}/mensajes`, usuarioId, {
      method: "POST",
      body: JSON.stringify({ texto }),
    }),
  urlReporteHtml: (reporteId: string, usuarioId: string) =>
    `/api/reportes/${encodeURIComponent(reporteId)}/html?usuario_id=${encodeURIComponent(usuarioId)}`,
};
