import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { useSesion } from "../App";
import ListaEspacios from "../components/ListaEspacios";
import NuevoEspacio from "../components/NuevoEspacio";
import type { EspacioResumen, Workspace as WorkspaceInfo } from "../types";

export default function Workspace() {
  const { usuario } = useSesion();
  const usuarioId = usuario!.id;

  const [info, setInfo] = useState<WorkspaceInfo | null>(null);
  const [abiertos, setAbiertos] = useState<EspacioResumen[]>([]);
  const [cerrados, setCerrados] = useState<EspacioResumen[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mostrarNuevo, setMostrarNuevo] = useState(false);

  const cargar = useCallback(() => {
    setCargando(true);
    setError(null);
    Promise.all([
      api.workspace(usuarioId),
      api.espacios(usuarioId, "abierto"),
      api.espacios(usuarioId, "cerrado"),
    ]).then(([ws, ab, ce]) => {
      setInfo(ws);
      setAbiertos(ab);
      setCerrados(ce);
      setCargando(false);
    }).catch((err) => {
      console.error(err);
      setError("No se pudo cargar la información del workspace.");
    }).finally(() => {
      setCargando(false);
    });
  }, [usuarioId]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  if (error) {
    return (
      <div className="tarjeta">
        <p className="error">{error}</p>
        <button className="btn secundario" onClick={cargar}>
          Reintentar
        </button>
      </div>
    );
  }

  if (cargando) {
    return <p className="cargando">Cargando tu workspace...</p>;
  }

  return (
    <>
      <div className="hero compacto">
        <div>
          <div className="kicker">WORKSPACE</div>
          <h1>{info?.nombre}</h1>
          <p>{info?.dueno.nombre}</p>
        </div>
        <div className="metrica">
          <div className="valor">{info?.espacios_abiertos ?? 0}</div>
          <div className="etiqueta">Espacios abiertos</div>
        </div>
      </div>

      <div className="barra-acciones">
        {!mostrarNuevo && (
          <button className="btn" onClick={() => setMostrarNuevo(true)}>
            + Abrir nuevo espacio
          </button>
        )}
      </div>

      {mostrarNuevo && (
        <NuevoEspacio
          usuarioId={usuarioId}
          onCancelar={() => setMostrarNuevo(false)}
          onCreado={() => {
            setMostrarNuevo(false);
            cargar();
          }}
        />
      )}

      <ListaEspacios titulo="Espacios abiertos" espacios={abiertos} vacio="No tienes espacios abiertos." />
      <ListaEspacios titulo="Espacios cerrados" espacios={cerrados} vacio="Todavía no has cerrado ningún espacio." />
    </>
  );
}
