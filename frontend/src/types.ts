export type TipoUsuario = "dueno" | "cliente";

export interface Usuario {
  id: string;
  nombre: string;
  email: string;
  empresa: string;
  tipo: TipoUsuario;
}

export interface Workspace {
  id: string;
  nombre: string;
  dueno: { id: string; nombre: string; empresa: string };
  espacios_abiertos: number;
}

export type EstatusEspacio = "abierto" | "cerrado";

export interface EspacioResumen {
  id: string;
  nombre: string;
  estatus: EstatusEspacio;
  reporte_id: string;
  creado_en: string;
  cerrado_en: string | null;
}

export interface Invitado {
  id: string;
  nombre: string;
  empresa: string;
  invitado_en: string;
}

/** Un cliente que todavía se puede invitar a un espacio. */
export interface Cliente {
  id: string;
  nombre: string;
  empresa: string;
}

export interface EspacioDetalle extends EspacioResumen {
  workspace_id: string;
  dueno: { id: string; nombre: string; empresa: string };
  reporte: { id: string; titulo: string } | null;
  invitados: Invitado[];
}

export interface Reporte {
  id: string;
  titulo: string;
}

export interface Mensaje {
  id: string;
  texto: string;
  enviado_en: string;
  autor: { id: string; nombre: string; empresa: string };
}
