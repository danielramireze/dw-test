import { createContext, useContext, useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api, ApiError } from "./api";
import type { Usuario } from "./types";
import Login from "./pages/Login";
import Workspace from "./pages/Workspace";
import MisEspacios from "./pages/MisEspacios";
import Espacio from "./pages/Espacio";
import Layout from "./components/Layout";

interface Sesion {
  usuario: Usuario | null;
  entrar: (u: Usuario) => void;
  salir: () => void;
}

const SesionContext = createContext<Sesion>({ usuario: null, entrar: () => {}, salir: () => {} });
export const useSesion = () => useContext(SesionContext);

const LLAVE = "espacios.usuario";

/** Lee la sesión guardada. Si el valor está dañado o no tiene la forma de un usuario, lo borra y no hay sesión. */
function leerSesion(): Usuario | null {
  const guardado = localStorage.getItem(LLAVE);
  if (!guardado) return null;
  try {
    const u = JSON.parse(guardado);
    if (u && typeof u.id === "string" && (u.tipo === "dueno" || u.tipo === "cliente")) return u as Usuario;
  } catch {
    /* no es JSON */
  }
  // Sin esto la aplicación fallaría igual en cada recarga, hasta borrar el valor a mano.
  localStorage.removeItem(LLAVE);
  return null;
}

export default function App() {
  const navigate = useNavigate();
  const [usuario, setUsuario] = useState<Usuario | null>(leerSesion);

  // Si el usuario guardado ya no existe en el back, se cierra la sesión.
  useEffect(() => {
    if (!usuario) return;
    api.me(usuario.id).catch((e) => {
      // Solo el 401 significa que el usuario ya no existe. Un fallo de red o un error del servidor
      // no cierran la sesión: cada pantalla muestra su propio error y el usuario conserva dónde estaba.
      if (e instanceof ApiError && e.status === 401) {
        localStorage.removeItem(LLAVE);
        setUsuario(null);
      }
    });
  }, [usuario]);

  const sesion: Sesion = {
    usuario,
    entrar: (u) => {
      localStorage.setItem(LLAVE, JSON.stringify(u));
      setUsuario(u);
      navigate(u.tipo === "dueno" ? "/workspace" : "/espacios");
    },
    salir: () => {
      localStorage.removeItem(LLAVE);
      setUsuario(null);
      navigate("/login");
    },
  };

  const inicio = usuario ? (usuario.tipo === "dueno" ? "/workspace" : "/espacios") : "/login";
  // El workspace es la pantalla del dueño y la lista de invitaciones la del cliente: quien abre
  // la del otro rol va a su propio inicio. El detalle de un espacio lo usan los dos.
  const aInicio = <Navigate to={inicio} replace />;

  return (
    <SesionContext.Provider value={sesion}>
      <Routes>
        <Route path="/login" element={usuario ? <Navigate to={inicio} replace /> : <Login />} />
        <Route element={usuario ? <Layout /> : <Navigate to="/login" replace />}>
          <Route path="/workspace" element={usuario?.tipo === "dueno" ? <Workspace /> : aInicio} />
          <Route path="/espacios" element={usuario?.tipo === "cliente" ? <MisEspacios /> : aInicio} />
          <Route path="/espacios/:id" element={<Espacio />} />
        </Route>
        <Route path="*" element={aInicio} />
      </Routes>
    </SesionContext.Provider>
  );
}
