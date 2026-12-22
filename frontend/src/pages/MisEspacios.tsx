import { useEffect, useState } from "react";
import { api } from "../api";
import { useSesion } from "../App";
import ListaEspacios from "../components/ListaEspacios";
import type { EspacioResumen } from "../types";

export default function MisEspacios() {
  const { usuario } = useSesion();
  const usuarioId = usuario!.id;

  const [abiertos, setAbiertos] = useState<EspacioResumen[]>([]);
  const [cerrados, setCerrados] = useState<EspacioResumen[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCargando(true);
    Promise.all([api.espacios(usuarioId, "abierto"), api.espacios(usuarioId, "cerrado")])
      .then(([ab, ce]) => {
        setAbiertos(ab);
        setCerrados(ce);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setCargando(false));
  }, [usuarioId]);

  if (cargando) return <p className="cargando">Cargando tus espacios...</p>;
  if (error) return <p className="error">{error}</p>;

  return (
    <>
      <div className="hero compacto">
        <div>
          <div className="kicker">MIS ESPACIOS</div>
          <h1>{usuario!.empresa}</h1>
          <p>Espacios a los que te han invitado</p>
        </div>
      </div>
      <ListaEspacios titulo="Espacios abiertos" espacios={abiertos} vacio="Nadie te ha invitado a un espacio todavía." />
      <ListaEspacios titulo="Espacios cerrados" espacios={cerrados} vacio="No tienes espacios cerrados." />
    </>
  );
}
