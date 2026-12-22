import { Link } from "react-router-dom";
import type { EspacioResumen } from "../types";

function fecha(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("es-MX", { year: "numeric", month: "short", day: "numeric" });
}

interface Props {
  titulo: string;
  espacios: EspacioResumen[];
  vacio: string;
}

export default function ListaEspacios({ titulo, espacios, vacio }: Props) {
  return (
    <section className="tarjeta">
      <div className="seccion">{titulo.toUpperCase()}</div>
      <h3>
        {titulo} <span className="conteo">{espacios.length}</span>
      </h3>
      {espacios.length === 0 ? (
        <p className="vacio">{vacio}</p>
      ) : (
        <ul className="lista">
          {espacios.map((e) => (
            <li key={e.id}>
              <Link to={`/espacios/${e.id}`} className="fila">
                <span className={`punto ${e.estatus}`} />
                <span className="nombre">{e.nombre}</span>
                <span className="meta">
                  {e.estatus === "cerrado" ? `Cerrado el ${fecha(e.cerrado_en)}` : `Abierto el ${fecha(e.creado_en)}`}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
