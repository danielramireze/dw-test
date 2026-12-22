import type { EspacioDetalle, EspacioResumen, EstatusEspacio, Reporte, Usuario, Workspace } from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, usuarioId: string | null, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", ...(init.headers as Record<string, string>) };
  if (usuarioId) headers["X-User-Id"] = usuarioId;
  const resp = await fetch(path, { ...init, headers });
  if (!resp.ok) {
    let detalle = resp.statusText;
    try {
      const cuerpo = await resp.json();
      if (typeof cuerpo?.detail === "string") detalle = cuerpo.detail;
    } catch {
      /* sin cuerpo JSON */
    }
    throw new ApiError(resp.status, detalle);
  }
  return (await resp.json()) as T;
}

export const api = {
  usuarios: () => request<Usuario[]>("/api/usuarios", null),
  me: (usuarioId: string) => request<Usuario>("/api/me", usuarioId),
  workspace: (usuarioId: string) => request<Workspace>("/api/workspace", usuarioId),
  espacios: (usuarioId: string, estatus: EstatusEspacio) =>
    request<EspacioResumen[]>(`/api/espacios?estatus=${estatus}`, usuarioId),
  espacio: (usuarioId: string, id: string) => request<EspacioDetalle>(`/api/espacios/${id}`, usuarioId),
  reportes: (usuarioId: string) => request<Reporte[]>("/api/reportes", usuarioId),
  crearEspacio: (usuarioId: string, datos: { nombre: string; reporte_id: string; invitados: string[] }) =>
    request<EspacioResumen>("/api/espacios", usuarioId, { method: "POST", body: JSON.stringify(datos) }),
  urlReporteHtml: (reporteId: string, usuarioId: string) =>
    `/api/reportes/${reporteId}/html?usuario_id=${encodeURIComponent(usuarioId)}`,
};
