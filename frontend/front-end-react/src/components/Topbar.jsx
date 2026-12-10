import React, { useState } from 'react';
import { Bell, Menu, LogOut } from 'lucide-react';
import { roleNames, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { Action, Result, useResource } from './ApiUI';

function Inbox() {
  const [offset, setOffset] = useState(0);
  const inbox = useResource('/notificaciones?limit=4&offset=' + offset);
  return (
    <section className="absolute z-50 right-3 top-full p-4 bg-white rounded-xl shadow-xl w-80 max-w-full">
      <h3>Notificaciones</h3>
      <Result resource={inbox}>
        {(data) => (
          <>
            <p>{data.unread_count} sin leer</p>
            {data.items.length === 0 && <p>Sin avisos.</p>}
            {data.items.map((n) => (
              <article key={n.source + n.id}>
                <strong>{n.title}</strong>
                {!n.read_at && (
                  <Action
                    run={async () => {
                      await api('/notificaciones/' + n.source + '/' + n.id + '/leida', {
                        method: 'PUT',
                      });
                      inbox.reload();
                    }}
                  >
                    <button>Marcar leída</button>
                  </Action>
                )}
              </article>
            ))}
            <div className="row">
              <button disabled={!offset} onClick={() => setOffset(offset - 4)}>
                Anterior
              </button>
              <button disabled={data.items.length < 4} onClick={() => setOffset(offset + 4)}>
                Siguiente
              </button>
            </div>
          </>
        )}
      </Result>
    </section>
  );
}
export default function Topbar({ onOpenMobileMenu }) {
  const { currentUser, logout } = useApp();
  const [open, setOpen] = useState(false);
  return (
    <header className="live relative flex items-center justify-between gap-2 px-4 py-2 border-b bg-white">
      <button className="lg:hidden" onClick={onOpenMobileMenu} aria-label="Abrir menú">
        <Menu />
      </button>
      <div>
        <strong>{currentUser.full_name}</strong>
        <div className="text-xs">{roleNames[currentUser.role]}</div>
      </div>
      <div className="row">
        <button aria-label="Notificaciones" aria-expanded={open} onClick={() => setOpen(!open)}>
          <Bell size={18} />
        </button>
        <button onClick={() => logout().catch(() => {})} className="flex items-center gap-2">
          <LogOut size={16} />
          Salir
        </button>
      </div>
      {open && <Inbox />}
    </header>
  );
}
