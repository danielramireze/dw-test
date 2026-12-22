import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "../api";
import type { Reporte, Usuario } from "../types";

interface Props {
  usuarioId: string;
  onCreado: () => void;
  onCancelar: () => void;
}

export default function NuevoEspacio({ usuarioId, onCreado, onCancelar }: Props) {
  const [reportes, setReportes] = useState<Reporte[]>([]);
  const [clientes, setClientes] = useState<Usuario[]>([]);
  const [nombre, setNombre] = useState("");
  const [reporteId, setReporteId] = useState("");
  const [invitados, setInvitados] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    Promise.all([api.reportes(usuarioId), api.usuarios()])
      .then(([reps, usuarios]) => {
        setReportes(reps);
        setClientes(usuarios.filter((u) => u.tipo === "cliente"));
      })
      .catch((e: Error) => setError(e.message));
  }, [usuarioId]);

  function alternar(id: string) {
    setInvitados((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    setError(null);
    // El atributo required del campo no detecta un nombre formado solo por espacios.
    const nombreLimpio = nombre.trim();
    if (!nombreLimpio) {
      setError("Escribe el nombre del espacio");
      return;
    }
    if (!reporteId) {
      setError("Elige el reporte que vas a compartir");
      return;
    }
    setEnviando(true);
    try {
      await api.crearEspacio(usuarioId, { nombre: nombreLimpio, reporte_id: reporteId, invitados });
      onCreado();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "No se pudo abrir el espacio");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form className="tarjeta formulario" onSubmit={enviar}>
      <div className="seccion">NUEVO</div>
      <h3>Abrir nuevo espacio</h3>

      <label>
        Nombre del espacio
        <input value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={80} required />
      </label>

      <label>
        Reporte a compartir
        <select value={reporteId} onChange={(e) => setReporteId(e.target.value)}>
          <option value="">Selecciona un reporte</option>
          {reportes.map((r) => (
            <option key={r.id} value={r.id}>
              {r.titulo}
            </option>
          ))}
        </select>
      </label>

      <fieldset>
        <legend>Clientes invitados</legend>
        {clientes.map((c) => (
          <label key={c.id} className="check">
            <input type="checkbox" checked={invitados.includes(c.id)} onChange={() => alternar(c.id)} />
            {c.nombre} · {c.empresa}
          </label>
        ))}
      </fieldset>

      {error && <p className="error">{error}</p>}

      <div className="acciones">
        <button type="button" className="btn secundario" onClick={onCancelar} disabled={enviando}>
          Cancelar
        </button>
        <button type="submit" className="btn" disabled={enviando}>
          {enviando ? "Abriendo..." : "Abrir espacio"}
        </button>
      </div>
    </form>
  );
}
