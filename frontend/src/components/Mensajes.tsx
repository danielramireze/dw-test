import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, pantallaDesactualizada } from "../api";
import type { Mensaje } from "../types";

const INTERVALO_RECARGA_MS = 10_000;
// El mismo máximo que valida el servidor.
const LONGITUD_MAXIMA = 4000;

/** Hora local del navegador en 24 horas, HH:mm. La fecha llega del servidor en UTC. */
function hora(fechaIso: string): string {
  const fecha = new Date(fechaIso);
  if (Number.isNaN(fecha.getTime())) return "";
  const dosCifras = (n: number) => String(n).padStart(2, "0");
  return `${dosCifras(fecha.getHours())}:${dosCifras(fecha.getMinutes())}`;
}

interface Props {
  espacioId: string;
  usuarioId: string;
  cerrado: boolean;
  /** El servidor respondió que el espacio cambió (se cerró, o el usuario ya no participa). */
  onDesactualizado: () => void;
}

export default function Mensajes({ espacioId, usuarioId, cerrado, onDesactualizado }: Props) {
  // En un ref para que una función nueva en cada render no reinicie la carga ni el intervalo.
  const avisar = useRef(onDesactualizado);
  avisar.current = onDesactualizado;

  // null: todavía no hay una lista que mostrar (primera carga, o el servidor negó el acceso).
  const [mensajes, setMensajes] = useState<Mensaje[] | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [errorEnvio, setErrorEnvio] = useState<string | null>(null);

  // Solo hay una carga a la vez: si la anterior no ha terminado, la recarga automática se salta su turno.
  // De otro modo, con una conexión lenta cada recarga descartaría a la anterior y la lista nunca llegaría.
  const cargaEnCurso = useRef<symbol | null>(null);
  // Avanza al enviar un mensaje y al salir de la pantalla. La respuesta de una carga solo se aplica si
  // no cambió mientras viajaba: así una carga que salió antes del envío no borra el mensaje recién enviado.
  const version = useRef(0);
  const lista = useRef<HTMLUListElement>(null);
  // Si el usuario subió a leer mensajes anteriores, una recarga no lo regresa al final.
  const pegadoAlFinal = useRef(true);

  const cargar = useCallback(
    async (aPeticionDelUsuario: boolean) => {
      if (aPeticionDelUsuario) {
        setCargando(true);
        setError(null);
      }
      if (cargaEnCurso.current) return; // la que está en camino traerá el resultado
      const estaCarga = Symbol();
      cargaEnCurso.current = estaCarga;
      const miVersion = version.current;
      try {
        const recibidos = await api.mensajes(usuarioId, espacioId);
        if (version.current !== miVersion) return;
        setMensajes(recibidos);
        setError(null);
      } catch (e) {
        if (version.current !== miVersion) return;
        setError(e instanceof ApiError ? e.message : "No se pudieron cargar los mensajes");
        // Quien deja de participar en el espacio deja de ver sus mensajes: no se conserva la lista ya cargada.
        // Ante un fallo de red sí se conserva.
        if (e instanceof ApiError && e.status === 403) setMensajes(null);
        // La pantalla del espacio se vuelve a leer: si el usuario ya no participa, deja de ver también el reporte.
        if (pantallaDesactualizada(e)) avisar.current();
      } finally {
        if (cargaEnCurso.current === estaCarga) cargaEnCurso.current = null;
        if (version.current === miVersion) setCargando(false);
      }
    },
    [espacioId, usuarioId],
  );

  // Se cargan al entrar y se recargan cada 10 segundos mientras la pantalla está abierta.
  useEffect(() => {
    setMensajes(null);
    setCargando(true);
    setError(null);
    pegadoAlFinal.current = true;
    cargar(false);
    const intervalo = window.setInterval(() => cargar(false), INTERVALO_RECARGA_MS);
    return () => {
      window.clearInterval(intervalo);
      // Las respuestas que lleguen después de salir se ignoran.
      version.current++;
      cargaEnCurso.current = null;
    };
  }, [cargar]);

  // El más reciente queda abajo: al llegar mensajes la lista baja hasta el final.
  useEffect(() => {
    const el = lista.current;
    if (el && pegadoAlFinal.current) el.scrollTop = el.scrollHeight;
  }, [mensajes]);

  function alDesplazar() {
    const el = lista.current;
    if (el) pegadoAlFinal.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  }

  const textoLimpio = texto.trim();

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    if (!textoLimpio || enviando) return;
    setEnviando(true);
    setErrorEnvio(null);
    try {
      const nuevo = await api.enviarMensaje(usuarioId, espacioId, textoLimpio);
      // Una carga que venía en camino puede no traer este mensaje: se descarta.
      version.current++;
      cargaEnCurso.current = null;
      pegadoAlFinal.current = true;
      setCargando(false);
      setTexto("");
      if (mensajes === null) {
        // No había lista (falló la carga): se pide completa para no mostrar solo este mensaje.
        cargar(false);
      } else {
        setMensajes((actuales) =>
          actuales === null || actuales.some((m) => m.id === nuevo.id) ? actuales : [...actuales, nuevo],
        );
      }
    } catch (e) {
      // El texto escrito se conserva para poder reintentar.
      setErrorEnvio(e instanceof ApiError ? e.message : "No se pudo enviar el mensaje");
      if (pantallaDesactualizada(e)) avisar.current();
    } finally {
      setEnviando(false);
    }
  }

  return (
    <>
      <h3>Mensajes</h3>

      {mensajes !== null && mensajes.length > 0 && (
        <ul className="mensajes" ref={lista} onScroll={alDesplazar}>
          {mensajes.map((m) => (
            <li key={m.id} className={m.autor.id === usuarioId ? "mensaje propio" : "mensaje"}>
              <div className="meta">
                <b>{m.autor.nombre}</b> · {m.autor.empresa} · <time dateTime={m.enviado_en}>{hora(m.enviado_en)}</time>
              </div>
              <div className="texto">{m.texto}</div>
            </li>
          ))}
        </ul>
      )}
      {mensajes !== null && mensajes.length === 0 && !error && (
        <p className="vacio">Todavía no hay mensajes en este espacio.</p>
      )}
      {mensajes === null && cargando && <p className="cargando">Cargando mensajes...</p>}
      {error && (
        <>
          <p className="error">{error}</p>
          <button type="button" className="btn secundario" onClick={() => cargar(true)} disabled={cargando}>
            Reintentar
          </button>
        </>
      )}

      {cerrado ? (
        <p className="vacio">Este espacio está cerrado. Ya no se pueden enviar mensajes.</p>
      ) : (
        <form className="caja-mensaje" onSubmit={enviar}>
          <input
            type="text"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            maxLength={LONGITUD_MAXIMA}
            placeholder="Escribe un mensaje"
            aria-label="Escribe un mensaje"
          />
          <button type="submit" className="btn" disabled={!textoLimpio || enviando}>
            Enviar
          </button>
        </form>
      )}
      {/* Fuera de la caja: si el envío falló porque el espacio se cerró, la caja desaparece y el motivo sigue a la vista. */}
      {errorEnvio && <p className="error">{errorEnvio}</p>}
    </>
  );
}
