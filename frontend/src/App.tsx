import { createContext, useContext, useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./api";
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

export default function App() {
  const navigate = useNavigate();
  const [usuario, setUsuario] = useState<Usuario | null>(() => {
    const guardado = localStorage.getItem(LLAVE);
    return guardado ? (JSON.parse(guardado) as Usuario) : null;
  });

  // Si el usuario guardado ya no existe en el back, se cierra la sesión.
  useEffect(() => {
    if (!usuario) return;
    api.me(usuario.id).catch(() => {
      localStorage.removeItem(LLAVE);
      setUsuario(null);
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

  return (
    <SesionContext.Provider value={sesion}>
      <Routes>
        <Route path="/login" element={usuario ? <Navigate to={inicio} replace /> : <Login />} />
        <Route element={usuario ? <Layout /> : <Navigate to="/login" replace />}>
          <Route path="/workspace" element={<Workspace />} />
          <Route path="/espacios" element={<MisEspacios />} />
          <Route path="/espacios/:id" element={<Espacio />} />
        </Route>
        <Route path="*" element={<Navigate to={inicio} replace />} />
      </Routes>
    </SesionContext.Provider>
  );
}
