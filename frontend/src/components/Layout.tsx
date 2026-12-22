import { Link, Outlet } from "react-router-dom";
import { useSesion } from "../App";

export default function Layout() {
  const { usuario, salir } = useSesion();
  if (!usuario) return null;
  const inicio = usuario.tipo === "dueno" ? "/workspace" : "/espacios";
  return (
    <div className="app">
      <header className="barra">
        <Link to={inicio} className="marca">
          <span className="logo">DAT'S WHY</span>
          <span className="sub">ESPACIOS</span>
        </Link>
        <div className="sesion">
          <span className="chip-usuario">
            <b>{usuario.nombre}</b> · {usuario.empresa} · {usuario.tipo === "dueno" ? "Dueño" : "Cliente"}
          </span>
          <button className="btn secundario" onClick={salir}>
            Salir
          </button>
        </div>
      </header>
      <main className="contenido">
        <Outlet />
      </main>
    </div>
  );
}
