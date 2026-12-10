import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';

export function useResource(path) {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState({});
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    api(path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setState({ path, revision, data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setState({ path, revision, error });
      });
    return () => controller.abort();
  }, [path, revision]);
  return {
    ...(state.path === path && state.revision === revision ? state : {}),
    reload: () => setRevision((x) => x + 1),
  };
}
export function Result({ resource, children, empty = 'Sin registros.', missing }) {
  if (resource.error?.status === 404 && missing) return <p>{missing}</p>;
  if (resource.error)
    return (
      <div role="alert">
        {resource.error.message} <button onClick={resource.reload}>Reintentar</button>
      </div>
    );
  if (resource.data === undefined) return <p role="status">Cargando…</p>;
  if (Array.isArray(resource.data) && !resource.data.length) return <p>{empty}</p>;
  return children(resource.data);
}
export function Action({ children, run, success, reset = false }) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState('');
  const { showToast } = useApp();
  async function submit(event) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    setBusy(true);
    setError('');
    try {
      await run(new FormData(form));
      if (reset) form.reset();
      if (success) showToast(success);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="action-form">
      <fieldset disabled={busy}>{children}</fieldset>
      {busy && <small role="status">Procesando…</small>}
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
export const stamp = (value) =>
  value
    ? new Intl.DateTimeFormat('es-CO', {
        dateStyle: 'medium',
        timeStyle: 'short',
        timeZone: 'America/Bogota',
      }).format(new Date(value))
    : '—';
export const localTime = (value) => new Date(value + ':00-05:00').toISOString();
export const statuses = {
  scheduled: 'Programada',
  held: 'Realizada',
  cancelled: 'Cancelada',
  open: 'Abierto',
  in_review: 'En revisión',
  approved: 'Aprobado',
  rejected: 'Rechazado',
  closed: 'Cerrado',
  action_plan: 'Plan de acción',
  draft: 'Borrador',
  pending: 'Pendiente',
  processing: 'En proceso',
  failed: 'Fallido',
};
export const status = (value) => statuses[value] || value;
export function PrivateFile({ path, name, children }) {
  return (
    <Action
      run={async () => {
        const file = await api(path, { blob: true });
        const url = URL.createObjectURL(file);
        const link = document.createElement('a');
        link.href = url;
        link.download = name;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }}
    >
      <button>{children}</button>
    </Action>
  );
}
