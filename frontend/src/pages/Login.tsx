import { useEffect, useState } from "react";
import { api } from "../api";
import { useSesion } from "../App";
import type { Usuario } from "../types";

export default function Login() {
  const { entrar } = useSesion();
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .usuarios()
      .then(setUsuarios)
      .catch(() => setError("No se pudo conectar con el servidor"));
  }, []);

  const duenos = usuarios.filter((u) => u.tipo === "dueno");
  const clientes = usuarios.filter((u) => u.tipo === "cliente");

  return (
    <div className="login">
      <div className="hero">
        <div className="kicker">GEOBEHAVIORAL INSIGHTS</div>
        <h1>Espacios</h1>
        <p>Comparte un reporte con tu cliente y platica sobre él en un mismo lugar.</p>
      </div>
      <div className="tarjeta">
        <div className="seccion">ACCESO SIMULADO</div>
        <h3>Entra como</h3>
        {error && <p className="error">{error}</p>}
        <h4>Dueños de workspace</h4>
        <div className="usuarios">
          {duenos.map((u) => (
            <button key={u.id} className="usuario" onClick={() => entrar(u)}>
              <b>{u.nombre}</b>
              <span>{u.empresa}</span>
            </button>
          ))}
        </div>
        <h4>Clientes</h4>
        <div className="usuarios">
          {clientes.map((u) => (
            <button key={u.id} className="usuario" onClick={() => entrar(u)}>
              <b>{u.nombre}</b>
              <span>{u.empresa}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
