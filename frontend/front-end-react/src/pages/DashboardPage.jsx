import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { Action, Result, useResource, stamp, status } from '../components/ApiUI';
const categories = {
  todos: 'Todos',
  copasst: 'COPASST',
  capacitacion: 'Capacitaciones',
  inspeccion: 'Inspecciones',
};
const dayOf = (v) =>
  new Intl.DateTimeFormat('en-CA', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    timeZone: 'America/Bogota',
  }).format(new Date(v));
function Metrics() {
  const metrics = useResource('/dashboard/metricas');
  return (
    <Result resource={metrics}>
      {(m) => (
        <div className="cards">
          {[
            [
              'Empleados registrados',
              m.registered_employees,
              (m.arl_sura_percent ?? '—') + ' % afiliación SURA',
            ],
            ['Actas vigentes', m.approved_minutes, m.quorum_verified + ' con quórum verificado'],
            ['Capacitaciones del mes', m.trainings_this_month, m.trainings_this_week + ' esta semana'],
            [
              'Autorreportes abiertos',
              m.open_reports,
              m.open_reports_by_priority.priority + ' prioritarios',
            ],
          ].map(([title, value, sub]) => (
            <article key={title}>
              <h3>{title}</h3>
              <strong className="text-3xl">{value}</strong>
              <p>{sub}</p>
            </article>
          ))}
        </div>
      )}
    </Result>
  );
}
function Confirmation({ event }) {
  const [attend, setAttend] = useState('yes');
  const { currentRole } = useApp();
  if (
    !event.requires_confirmation ||
    event.status !== 'scheduled' ||
    new Date(event.starts_at) <= new Date() ||
    currentRole === 'admin'
  )
    return null;
  const resource = event.category === 'copasst' ? 'reuniones' : 'capacitaciones';
  return (
    <details>
      <summary>Confirmar participación</summary>
      <Action
        success="Confirmación registrada."
        run={(f) =>
          api('/' + resource + '/' + event.id + '/confirmacion', {
            method: 'PUT',
            body: { will_attend: attend === 'yes', reason: attend === 'yes' ? null : f.get('reason') },
          })
        }
      >
        <label>
          Asistencia
          <select value={attend} onChange={(e) => setAttend(e.target.value)}>
            <option value="yes">Asistiré</option>
            <option value="no">No asistiré</option>
          </select>
        </label>
        {attend === 'no' && (
          <label>
            Motivo
            <select name="reason">
              {['incapacidad', 'vacaciones', 'viaje', 'otro'].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
        )}
        <button>Confirmar</button>
      </Action>
    </details>
  );
}
export default function DashboardPage() {
  const { currentRole } = useApp();
  const [month, setMonth] = useState(() => dayOf(Date.now()).slice(0, 7)),
    [cat, setCat] = useState('todos'),
    [selected, setSelected] = useState(null);
  const [year, num] = month.split('-').map(Number);
  const events = useResource(
    month ? '/dashboard/calendario?year=' + year + '&month=' + num + '&category=' + cat : null,
  );
  const count = new Date(year, num, 0).getDate(),
    blanks = (new Date(year, num - 1, 1).getDay() + 6) % 7;
  return (
    <div className="live">
      <h1>Panel de control</h1>
      {currentRole === 'admin' && <Metrics />}
      <section>
        <h2>Calendario de eventos SST</h2>
        <div className="row">
          <label>
            Mes
            <input
              type="month"
              required
              value={month}
              onChange={(e) => {
                if (e.target.value) {
                  setMonth(e.target.value);
                  setSelected(null);
                }
              }}
            />
          </label>
          <label>
            Categoría
            <select
              value={cat}
              onChange={(e) => {
                setCat(e.target.value);
                setSelected(null);
              }}
            >
              {Object.entries(categories).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
        </div>
        <Result resource={events} empty="Sin eventos en este período.">
          {(rows) => (
            <>
              <div className="grid grid-cols-7 mt-4 text-center text-xs">
                {['L', 'M', 'X', 'J', 'V', 'S', 'D'].map((d) => (
                  <b key={d}>{d}</b>
                ))}
                {Array.from({ length: blanks }, (_, i) => (
                  <span key={'b' + i} />
                ))}
                {Array.from({ length: count }, (_, i) => {
                  const day = month + '-' + String(i + 1).padStart(2, '0');
                  return (
                    <div className="min-h-12 border p-1" key={day}>
                      <span>{i + 1}</span>
                      {rows
                        .filter(
                          (e) =>
                            dayOf(e.starts_at) <= day && dayOf(new Date(e.ends_at).getTime() - 1) >= day,
                        )
                        .map((e) => (
                          <button
                            className="block max-w-full truncate"
                            key={e.category + e.id}
                            title={e.title}
                            onClick={() => setSelected(e)}
                          >
                            {e.title}
                          </button>
                        ))}
                    </div>
                  );
                })}
              </div>
              {selected && (
                <article>
                  <h3>{selected.title}</h3>
                  <p>
                    {stamp(selected.starts_at)} · {status(selected.status)}
                  </p>
                  <Confirmation event={selected} />
                </article>
              )}
            </>
          )}
        </Result>
      </section>
    </div>
  );
}
