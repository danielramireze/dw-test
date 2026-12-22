import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { useSesion } from "../App";
import type { EspacioDetalle, Invitado } from "../types";
import AccionesDueno from "../components/AccionesDueno";
import Mensajes from "../components/Mensajes";

export default function Espacio() {
  const { id } = useParams<{ id: string }>();
  const { usuario } = useSesion();
  const usuarioId = usuario!.id;

  const [espacio, setEspacio] = useState<EspacioDetalle | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<{ status: number; mensaje: string } | null>(null);
  const [quitando, setQuitando] = useState<string | null>(null);
  const [errorQuitar, setErrorQuitar] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    setCargando(true);
    setError(null);
    api
      .espacio(usuarioId, id)
      .then(setEspacio)
      .catch((e: unknown) => {
        if (e instanceof ApiError) setError({ status: e.status, mensaje: e.message });
        else setError({ status: 0, mensaje: "No se pudo cargar el espacio" });
      })
      .finally(() => setCargando(false));
  }, [id, usuarioId]);

  const volver = usuario!.tipo === "dueno" ? "/workspace" : "/espacios";

  async function quitar(invitado: Invitado) {
    if (!espacio || quitando) return;
    if (!window.confirm(`¿Quitar a ${invitado.nombre} del espacio?`)) return;
    setQuitando(invitado.id);
    setErrorQuitar(null);
    try {
      await api.quitarInvitado(usuarioId, espacio.id, invitado.id);
      setEspacio((actual) => actual && { ...actual, invitados: actual.invitados.filter((i) => i.id !== invitado.id) });
    } catch (e) {
      setErrorQuitar(e instanceof ApiError ? e.message : "No se pudo quitar al cliente");
    } finally {
      setQuitando(null);
    }
  }

  if (cargando) return <p className="cargando">Cargando el espacio...</p>;
  if (error) {
    return (
      <div className="tarjeta">
        <p className="error">{error.status === 403 ? "No tienes acceso a este espacio" : error.mensaje}</p>
        <Link to={volver} className="btn secundario">
          Volver
        </Link>
      </div>
    );
  }
  if (!espacio) return null;

  // Las acciones son del dueño del workspace, y en un espacio cerrado ya no se invita ni se quita a nadie.
  const esDueno = espacio.dueno.id === usuarioId;
  const puedeAdministrar = esDueno && espacio.estatus === "abierto";

  return (
    <>
      <div className="hero compacto">
        <div>
          <div className="kicker">ESPACIO · {espacio.estatus.toUpperCase()}</div>
          <h1>{espacio.nombre}</h1>
          <p>
            {espacio.invitados.length > 0
              ? `${espacio.dueno.empresa} con ${espacio.invitados.map((i) => i.empresa).join(", ")}`
              : `${espacio.dueno.empresa} · sin invitados`}
          </p>
        </div>
        <Link to={volver} className="btn secundario">
          Volver
        </Link>
      </div>

      <div className="espacio">
        <section className="tarjeta reporte">
          <div className="seccion">REPORTE</div>
          <h3>{espacio.reporte?.titulo ?? "Sin reporte"}</h3>
          {espacio.reporte && (
            <iframe
              title={espacio.reporte.titulo}
              src={api.urlReporteHtml(espacio.reporte.id, usuarioId)}
            />
          )}
        </section>

        <aside className="tarjeta conversacion">
          <div className="seccion">CONVERSACIÓN</div>
          <h3>Participantes</h3>
          <ul className="participantes">
            <li>
              <span>
                <b>{espacio.dueno.nombre}</b> · {espacio.dueno.empresa} · dueño
              </span>
            </li>
            {espacio.invitados.map((i) => (
              <li key={i.id}>
                <span>
                  <b>{i.nombre}</b> · {i.empresa}
                </span>
                {puedeAdministrar && (
                  <button
                    type="button"
                    className="btn secundario chico"
                    onClick={() => quitar(i)}
                    disabled={quitando !== null}
                  >
                    Quitar
                  </button>
                )}
              </li>
            ))}
          </ul>
          {errorQuitar && <p className="error">{errorQuitar}</p>}
          <Mensajes espacioId={espacio.id} usuarioId={usuarioId} cerrado={espacio.estatus === "cerrado"} />
          {puedeAdministrar && (
            <AccionesDueno
              espacio={espacio}
              usuarioId={usuarioId}
              onInvitado={(invitado) =>
                setEspacio((actual) => actual && { ...actual, invitados: [...actual.invitados, invitado] })
              }
              onCerrado={setEspacio}
            />
          )}
        </aside>
      </div>
    </>
  );
}
