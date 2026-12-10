import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { Action, Result, localTime, stamp, status, useResource } from '../components/ApiUI';
import { MeetingDocuments } from '../components/MeetingDocuments';

function MeetingForm({ meeting, done }) {
  const dt = (value) =>
    value ? new Date(new Date(value).getTime() - 5 * 3600000).toISOString().slice(0, 16) : '';
  return (
    <Action
      run={async (f) => {
        const body = Object.fromEntries(f);
        body.starts_at = localTime(body.starts_at);
        body.ends_at = localTime(body.ends_at);
        if (!meeting) body.requires_confirmation = f.has('requires_confirmation');
        await api('/reuniones' + (meeting ? '/' + meeting.id : ''), {
          method: meeting ? 'PATCH' : 'POST',
          body,
        });
        done();
      }}
      success="Convocatoria guardada."
    >
      <label>
        Tipo
        <select name="meeting_type" defaultValue={meeting?.meeting_type || 'ordinary'}>
          <option value="ordinary">Ordinaria</option>
          <option value="extraordinary">Extraordinaria</option>
        </select>
      </label>
      {[
        ['title', 'Título'],
        ['topic', 'Tema'],
        ['modality', 'Modalidad'],
        ['location', 'Lugar o enlace'],
      ].map(([k, l]) => (
        <label key={k}>
          {l}
          <input required minLength="2" name={k} defaultValue={meeting?.[k] || ''} />
        </label>
      ))}
      <label>
        Inicio (Bogotá)
        <input type="datetime-local" required name="starts_at" defaultValue={dt(meeting?.starts_at)} />
      </label>
      <label>
        Fin (Bogotá)
        <input type="datetime-local" required name="ends_at" defaultValue={dt(meeting?.ends_at)} />
      </label>
      <label>
        Orden del día
        <textarea name="agenda" required minLength="2" defaultValue={meeting?.agenda || ''} />
      </label>
      {!meeting && (
        <label>
          Requiere confirmación
          <input type="checkbox" name="requires_confirmation" />
        </label>
      )}
      <button>Guardar convocatoria</button>
    </Action>
  );
}
function Meeting({ id, manager, refresh }) {
  const path = '/reuniones/' + id,
    detail = useResource(path),
    [edit, setEdit] = useState(false);
  return (
    <Result resource={detail}>
      {(m) => (
        <section>
          <h2>{m.title}</h2>
          <p>
            {m.location} · {m.modality}
          </p>
          <pre>{m.agenda}</pre>
          {manager && m.status === 'scheduled' && (
            <>
              <button onClick={() => setEdit(!edit)}>Editar convocatoria</button>
              {edit && (
                <MeetingForm
                  meeting={m}
                  done={() => {
                    setEdit(false);
                    detail.reload();
                    refresh();
                  }}
                />
              )}
              <details>
                <summary>Cancelar reunión</summary>
                <Action
                  run={async () => {
                    await api(path + '/cancel', { method: 'PATCH' });
                    refresh();
                    detail.reload();
                  }}
                >
                  <button>Confirmar cancelación</button>
                </Action>
              </details>
            </>
          )}
          {manager && (
            <>
              <h3>Asistencia y quórum</h3>
              {m.attendees.map((a) => (
                <Action
                  key={a.attendee_id}
                  run={async (f) => {
                    await api(path + '/asistencia/' + a.attendee_id, {
                      method: 'PUT',
                      body: { attended: f.get('present') === 'yes' },
                    });
                    detail.reload();
                  }}
                >
                  <label>
                    {a.full_name}
                    <select
                      required
                      name="present"
                      defaultValue={a.attended === null ? '' : a.attended ? 'yes' : 'no'}
                    >
                      <option value="">Sin registrar</option>
                      <option value="yes">Presente</option>
                      <option value="no">Ausente</option>
                    </select>
                  </label>
                  <button>Guardar asistencia</button>
                </Action>
              ))}
              <p>
                {m.quorum.present_count} presentes de {m.quorum.member_count} convocados.
              </p>
              <Action
                run={() => api(path + '/quorum/verificar', { method: 'POST' })}
                success="Verificación de quórum registrada."
              >
                <button>Registrar verificación de quórum</button>
              </Action>
              <MeetingDocuments meeting={id} />
            </>
          )}
          {!manager && (
            <details>
              <summary>Sugerir corrección al borrador</summary>
              <Action
                reset
                success="Sugerencia enviada."
                run={(f) =>
                  api(path + '/acta/sugerencias', { method: 'POST', body: Object.fromEntries(f) })
                }
              >
                <label>
                  Corrección
                  <textarea required name="content" maxLength="4000" />
                </label>
                <button>Enviar sugerencia</button>
              </Action>
            </details>
          )}
        </section>
      )}
    </Result>
  );
}
export default function ReunionesPage() {
  const { currentRole } = useApp(),
    manager = ['admin', 'secretary'].includes(currentRole);
  const rows = useResource('/reuniones'),
    [create, setCreate] = useState(false),
    [id, setId] = useState(null);
  return (
    <div className="live">
      <h1>Reuniones COPASST</h1>
      {manager && (
        <button className="primary" onClick={() => setCreate(!create)}>
          {create ? 'Cerrar formulario' : 'Agendar reunión'}
        </button>
      )}
      {create && (
        <section>
          <MeetingForm
            done={() => {
              setCreate(false);
              rows.reload();
            }}
          />
        </section>
      )}
      <Result resource={rows} empty="Sin reuniones visibles.">
        {(meetings) => (
          <div className="cards">
            {meetings.map((m) => (
              <article key={m.id}>
                <h3>{m.title}</h3>
                <p>
                  {stamp(m.starts_at)} · {status(m.status)}
                </p>
                <button onClick={() => setId(m.id)}>Ver reunión</button>
              </article>
            ))}
          </div>
        )}
      </Result>
      {id && <Meeting key={id} id={id} manager={manager} refresh={rows.reload} />}
    </div>
  );
}
