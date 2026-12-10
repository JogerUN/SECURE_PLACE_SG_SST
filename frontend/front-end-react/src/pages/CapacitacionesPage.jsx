import React, { useState } from 'react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';
import { Action, Result, localTime, stamp, status, useResource } from '../components/ApiUI';
function Schedule({ done }) {
  const users = useResource('/users');
  return (
    <section>
      <h2>Programar capacitación</h2>
      <Action
        success="Capacitación programada."
        run={async (f) => {
          const body = Object.fromEntries(f);
          body.starts_at = localTime(body.starts_at);
          body.ends_at = localTime(body.ends_at);
          body.participant_ids = f.getAll('participant_ids').map(Number);
          body.requires_confirmation = f.has('requires_confirmation');
          await api('/capacitaciones', { method: 'POST', body });
          done();
        }}
      >
        {[
          ['title', 'Título'],
          ['topic', 'Tema'],
          ['instructor', 'Facilitador'],
        ].map(([k, l]) => (
          <label key={k}>
            {l}
            <input name={k} required minLength="2" />
          </label>
        ))}
        <label>
          Inicio (Bogotá)
          <input type="datetime-local" required name="starts_at" />
        </label>
        <label>
          Fin (Bogotá)
          <input type="datetime-local" required name="ends_at" />
        </label>
        <Result resource={users}>
          {(rows) => (
            <label>
              Participantes
              <select multiple required name="participant_ids">
                {rows
                  .filter((u) => u.role === 'employee' && u.is_active)
                  .map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.full_name}
                    </option>
                  ))}
              </select>
            </label>
          )}
        </Result>
        <label>
          Requiere confirmación
          <input type="checkbox" name="requires_confirmation" />
        </label>
        <button disabled={!users.data}>Guardar capacitación</button>
      </Action>
    </section>
  );
}
function Roster({ path, open }) {
  const r = useResource(path + '/asistencia');
  return (
    <Result resource={r}>
      {(rows) =>
        rows.map((a) => (
          <p key={a.employee_id}>
            {a.full_name} · {a.attended === null ? 'Sin registrar' : a.attended ? 'Presente' : 'Ausente'}
          </p>
        ))
      }
    </Result>
  );
}
export default function CapacitacionesPage() {
  const { currentRole } = useApp();
  const admin = currentRole === 'admin',
    list = useResource('/capacitaciones'),
    [create, setCreate] = useState(false),
    [selected, select] = useState(null);
  return (
    <div className="live">
      <h1>Capacitaciones</h1>
      {admin && (
        <button className="primary" onClick={() => setCreate(!create)}>
          {create ? 'Cerrar formulario' : 'Programar capacitación'}
        </button>
      )}
      {create && admin && (
        <Schedule
          done={() => {
            setCreate(false);
            list.reload();
          }}
        />
      )}
      <Result resource={list} empty="Sin capacitaciones asignadas.">
        {(rows) =>
          rows.map((t) => {
            const path = '/capacitaciones/' + t.id;
            return (
              <article key={t.id}>
                <h3>{t.title}</h3>
                <p>
                  {t.topic} · {t.instructor}
                </p>
                <p>
                  {stamp(t.starts_at)} – {stamp(t.ends_at)} · {status(t.status)}
                </p>
                {admin && (
                  <>
                    <button onClick={() => select(selected === t.id ? null : t.id)}>
                      Lista de asistencia
                    </button>
                    {selected === t.id && <Roster path={path} />}
                  </>
                )}
                {admin && t.status === 'scheduled' && (
                  <details>
                    <summary>Gestionar capacitación</summary>
                    <Action
                      success="Capacitación cancelada."
                      run={async () => {
                        await api(path + '/cancel', { method: 'PATCH' });
                        list.reload();
                      }}
                    >
                      <button>Confirmar cancelación</button>
                    </Action>
                    {!t.attendance_open && new Date(t.ends_at) <= new Date() && (
                      <Action
                        success="Registro habilitado."
                        run={async () => {
                          await api(path + '/asistencia/activar', { method: 'POST' });
                          list.reload();
                        }}
                      >
                        <button>Activar registro de asistencia</button>
                      </Action>
                    )}
                  </details>
                )}
                {!admin && t.attendance_open && t.status === 'scheduled' && (
                  <Action
                    success="Asistencia registrada."
                    run={(f) =>
                      api(path + '/asistencia', {
                        method: 'POST',
                        body: { attended: f.get('present') === 'yes' },
                      })
                    }
                  >
                    <label>
                      Asistencia
                      <select name="present">
                        <option value="yes">Presente</option>
                        <option value="no">Ausente</option>
                      </select>
                    </label>
                    <button>Registrar asistencia</button>
                  </Action>
                )}
              </article>
            );
          })
        }
      </Result>
    </div>
  );
}
