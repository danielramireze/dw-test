import { FormEvent, useEffect, useState } from "react";
import { api, ApiError, pantallaDesactualizada } from "../api";
import type { Cliente, EspacioDetalle, Invitado } from "../types";

interface Props {
  espacio: EspacioDetalle;
  usuarioId: string;
  onInvitado: (invitado: Invitado) => void;
  onCerrado: (espacio: EspacioDetalle) => void;
  /** El servidor respondió que el espacio cambió (se cerró, o cambiaron sus invitados). */
  onDesactualizado: () => void;
}

/** Invitar a un cliente y cerrar el espacio. Se monta solo para el dueño; las acciones, solo con el espacio abierto. */
export default function AccionesDueno({ espacio, usuarioId, onInvitado, onCerrado, onDesactualizado }: Props) {
  const abierto = espacio.estatus === "abierto";

  // null: la lista todavía no llega o no se pudo cargar.
  const [invitables, setInvitables] = useState<Cliente[] | null>(null);
  const [errorLista, setErrorLista] = useState<string | null>(null);
  const [intento, setIntento] = useState(0);

  const [elegido, setElegido] = useState("");
  const [invitando, setInvitando] = useState(false);
  const [errorInvitar, setErrorInvitar] = useState<string | null>(null);

  const [cerrando, setCerrando] = useState(false);
  const [errorCerrar, setErrorCerrar] = useState<string | null>(null);

  // La lista del selector se vuelve a pedir cada vez que cambian los invitados: al invitar, el cliente
  // sale del selector; al quitarlo, vuelve a aparecer.
  const invitadosActuales = espacio.invitados.map((i) => i.id).join(",");
  useEffect(() => {
    if (!abierto) return;
    let vigente = true;
    api
      .invitables(usuarioId, espacio.id)
      .then((lista) => {
        if (!vigente) return;
        setInvitables(lista);
        setErrorLista(null);
      })
      .catch((e) => {
        if (vigente) setErrorLista(e instanceof ApiError ? e.message : "No se pudo cargar la lista de clientes");
      });
    return () => {
      vigente = false;
    };
  }, [espacio.id, usuarioId, invitadosActuales, intento, abierto]);

  // Mientras llega la lista nueva no se ofrece a quien ya aparece en Participantes.
  const opciones = (invitables ?? []).filter((c) => !espacio.invitados.some((i) => i.id === c.id));
  const sinClientesPorInvitar = invitables !== null && opciones.length === 0;
  const seleccion = opciones.some((c) => c.id === elegido) ? elegido : "";

  async function invitar(ev: FormEvent) {
    ev.preventDefault();
    if (!seleccion || invitando) return;
    setInvitando(true);
    setErrorInvitar(null);
    try {
      const invitado = await api.invitar(usuarioId, espacio.id, seleccion);
      setElegido("");
      onInvitado(invitado);
    } catch (e) {
      setErrorInvitar(e instanceof ApiError ? e.message : "No se pudo invitar al cliente");
      if (pantallaDesactualizada(e)) onDesactualizado();
    } finally {
      setInvitando(false);
    }
  }

  async function cerrar() {
    if (cerrando) return;
    if (!window.confirm("¿Cerrar este espacio? Ya no se podrán enviar mensajes.")) return;
    setCerrando(true);
    setErrorCerrar(null);
    try {
      onCerrado(await api.cerrarEspacio(usuarioId, espacio.id));
    } catch (e) {
      setErrorCerrar(e instanceof ApiError ? e.message : "No se pudo cerrar el espacio");
      setCerrando(false);
      if (pantallaDesactualizada(e)) onDesactualizado();
    }
  }

  // El espacio se cerró desde otra sesión mientras esta pantalla estaba abierta: las acciones desaparecen,
  // pero el motivo por el que falló el último intento sigue a la vista.
  if (!abierto) {
    return (
      <>
        {errorInvitar && <p className="error">{errorInvitar}</p>}
        {errorCerrar && <p className="error">{errorCerrar}</p>}
      </>
    );
  }

  return (
    <>
      <h3>Acciones del dueño</h3>

      <h4>Invitar cliente</h4>
      <form className="invitar-cliente" onSubmit={invitar}>
        <select
          value={seleccion}
          onChange={(e) => setElegido(e.target.value)}
          disabled={opciones.length === 0}
          aria-label="Cliente a invitar"
        >
          <option value="">{sinClientesPorInvitar ? "No quedan clientes por invitar" : "Selecciona un cliente"}</option>
          {opciones.map((c) => (
            <option key={c.id} value={c.id}>
              {c.nombre} · {c.empresa}
            </option>
          ))}
        </select>
        <button type="submit" className="btn" disabled={!seleccion || invitando}>
          Invitar
        </button>
      </form>
      {errorInvitar && <p className="error">{errorInvitar}</p>}
      {errorLista && (
        <>
          <p className="error">{errorLista}</p>
          <button type="button" className="btn secundario" onClick={() => setIntento((n) => n + 1)}>
            Reintentar
          </button>
        </>
      )}

      <div className="cerrar-espacio">
        <button type="button" className="btn secundario" onClick={cerrar} disabled={cerrando}>
          Cerrar espacio
        </button>
      </div>
      {errorCerrar && <p className="error">{errorCerrar}</p>}
    </>
  );
}
