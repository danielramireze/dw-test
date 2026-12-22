import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { useSesion } from "../App";
import type { EspacioDetalle } from "../types";
import Mensajes from "../components/Mensajes";

export default function Espacio() {
  const { id } = useParams<{ id: string }>();
  const { usuario } = useSesion();
  const usuarioId = usuario!.id;

  const [espacio, setEspacio] = useState<EspacioDetalle | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<{ status: number; mensaje: string } | null>(null);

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

  if (cargando) return <p className="cargando">Cargando el espacio...</p>;
  if (error) {
    return (
      <div className="tarjeta">
        <h3>{error.status === 403 ? "No tienes acceso a este espacio" : error.mensaje}</h3>
        <Link to={volver} className="btn secundario">
          Volver
        </Link>
      </div>
    );
  }
  if (!espacio) return null;

  return (
    <>
      <div className="hero compacto">
        <div>
          <div className="kicker">ESPACIO · {espacio.estatus.toUpperCase()}</div>
          <h1>{espacio.nombre}</h1>
          <p>
            {espacio.dueno.empresa} con{" "}
            {espacio.invitados.length > 0 ? espacio.invitados.map((i) => i.empresa).join(", ") : "sin invitados"}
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
              <b>{espacio.dueno.nombre}</b> · {espacio.dueno.empresa} · dueño
            </li>
            {espacio.invitados.map((i) => (
              <li key={i.id}>
                <b>{i.nombre}</b> · {i.empresa}
              </li>
            ))}
          </ul>
          <Mensajes espacioId={espacio.id} usuarioId={usuarioId} cerrado={espacio.estatus === "cerrado"} />
        </aside>
      </div>
    </>
  );
}
