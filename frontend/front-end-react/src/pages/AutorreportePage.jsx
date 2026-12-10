import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { Action, Result, PrivateFile, stamp, status, useResource, localTime } from '../components/ApiUI';
const types = {
  unsafe_condition: 'Condición insegura',
  unsafe_act: 'Acto inseguro',
  incident: 'Accidente o incidente',
  risk: 'Riesgo',
  sick_leave: 'Incapacidad',
};
export default function AutorreportePage() {
  const { currentRole, reportModalOpen, setReportModalOpen } = useApp();
  const reports = useResource('/autorreportes');
  const [type, setType] = useState('unsafe_condition');
  async function create(f) {
    f.set('occurred_at', localTime(f.get('occurred_at')));
    const file = f.get('file');
    if (!file?.size) f.delete('file');
    await api('/autorreportes', { method: 'POST', body: file?.size ? f : Object.fromEntries(f) });
    reports.reload();
    setReportModalOpen(false);
  }
  return (
    <div className="live">
      <h1>Autorreportes e incapacidades</h1>
      <button className="primary" onClick={() => setReportModalOpen(!reportModalOpen)}>
        {reportModalOpen ? 'Cerrar formulario' : 'Radicar autorreporte'}
      </button>
      {reportModalOpen && (
        <section>
          <Action run={create} success="Reporte radicado.">
            <label>
              Tipo de reporte
              <select name="report_type" value={type} onChange={(e) => setType(e.target.value)}>
                {Object.entries(types).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Clasificación
              <input name="classification" required minLength="2" maxLength="100" />
            </label>
            <label>
              Ubicación
              <input name="location" required minLength="2" maxLength="255" />
            </label>
            <label>
              Fecha y hora (Bogotá)
              <input type="datetime-local" required name="occurred_at" />
            </label>
            <label>
              Descripción
              <textarea name="description" required minLength="5" maxLength="10000" />
            </label>
            {type === 'sick_leave' && (
              <label>
                Días otorgados
                <input type="number" min="1" required name="days_granted" />
              </label>
            )}
            <label>
              Soporte
              <input
                key={type}
                name="file"
                type="file"
                accept={
                  type === 'sick_leave' ? 'application/pdf' : 'image/jpeg,image/png,application/pdf'
                }
                required={type === 'sick_leave'}
              />
            </label>
            <button>Enviar reporte</button>
          </Action>
        </section>
      )}
      <Result resource={reports} empty="Sin autorreportes registrados.">
        {(rows) =>
          rows.map((r) => (
            <article key={r.id}>
              <h3>
                {r.reference} · {types[r.report_type]}
              </h3>
              <p>
                {stamp(r.occurred_at)} · {status(r.status)}
              </p>
              <p>
                {r.location} · {r.classification}
              </p>
              <p>{r.description}</p>
              {r.days_granted && <p>{r.days_granted} días concedidos</p>}
              {r.decision_reason && <p>Decisión: {r.decision_reason}</p>}
              <PrivateFile path={'/autorreportes/' + r.id + '/evidence'} name={r.reference}>
                Consultar soporte
              </PrivateFile>
              {currentRole === 'admin' && !['approved', 'rejected', 'closed'].includes(r.status) && (
                <details>
                  <summary>Revisar caso</summary>
                  <Action
                    success="Decisión registrada."
                    run={async (f) => {
                      await api('/autorreportes/' + r.id + '/decision', {
                        method: 'PATCH',
                        body: Object.fromEntries(f),
                      });
                      reports.reload();
                    }}
                  >
                    <label>
                      Estado
                      <select name="status">
                        {['in_review', 'action_plan', 'closed', 'approved', 'rejected'].map((s) => (
                          <option key={s} value={s}>
                            {status(s)}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Justificación
                      <textarea name="reason" minLength="5" required />
                    </label>
                    <button>Guardar decisión</button>
                  </Action>
                </details>
              )}
            </article>
          ))
        }
      </Result>
    </div>
  );
}
