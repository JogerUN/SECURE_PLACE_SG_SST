import React, { useState } from 'react';
import { api, attachment } from '../services/api';
import { Action, Result, useResource, stamp, status } from './ApiUI';
import { useApp } from '../context/AppContext';

function Transcript({ path, onApproved }) {
  const text = useResource(path + '/transcripcion');
  return (
    <Result resource={text}>
      {(t) => (
        <article>
          <h3>Transcripción · {status(t.status)}</h3>
          {['pending', 'failed'].includes(t.status) && (
            <Action
              run={async () => {
                await api(path + '/transcribir', { method: 'POST' });
                text.reload();
              }}
            >
              <button>Transcribir audio localmente</button>
            </Action>
          )}
          {t.status === 'in_review' && (
            <>
              <Action
                success="Corrección guardada."
                run={async (f) => {
                  await api(path + '/transcripcion', {
                    method: 'PATCH',
                    body: { content: f.get('content') },
                  });
                  text.reload();
                }}
              >
                <label>
                  Texto reconocido
                  <textarea name="content" defaultValue={t.content} required />
                </label>
                <button>Guardar corrección</button>
              </Action>
              <Action
                run={async () => {
                  await api(path + '/transcripcion/aprobar', { method: 'POST' });
                  text.reload();
                }}
              >
                <button>Aprobar texto guardado</button>
              </Action>
            </>
          )}
          {t.status === 'approved' && (
            <>
              <pre>{t.content}</pre>
              <Action run={() => onApproved(t.id)}>
                <button>Generar resumen desde esta transcripción</button>
              </Action>
            </>
          )}
        </article>
      )}
    </Result>
  );
}
export function MeetingDocuments({ meeting }) {
  const path = '/reuniones/' + meeting;
  const recordings = useResource(path + '/audio'),
    summary = useResource(path + '/resumen');
  const [selected, setSelected] = useState(null);
  const { navigateToView } = useApp();
  return (
    <section>
      <h2>Audio, transcripción y resumen</h2>
      <Action
        reset
        success="Grabación cargada."
        run={async (f) => {
          const result = await api(path + '/audio', {
            method: 'POST',
            body: attachment(f.get('audio')),
          });
          setSelected(result.id);
          recordings.reload();
        }}
      >
        <label>
          Grabación de la sesión
          <input type="file" name="audio" accept=".mp3,.webm,.wav" required />
        </label>
        <button>Cargar audio</button>
      </Action>
      <Result resource={recordings} empty="Sin grabaciones.">
        {(rows) => (
          <div className="row">
            {rows.map((r) => (
              <button onClick={() => setSelected(r.id)} key={r.id}>
                Grabación {r.id} · {stamp(r.uploaded_at)}
              </button>
            ))}
          </div>
        )}
      </Result>
      {selected && (
        <Transcript
          key={selected}
          path={path + '/audio/' + selected}
          onApproved={async (transcript_id) => {
            await api(path + '/resumen/generar', { method: 'POST', body: { transcript_id } });
            summary.reload();
          }}
        />
      )}
      <Result resource={summary} missing="Aún no hay resumen ejecutivo.">
        {(s) => (
          <article>
            <h3>Resumen ejecutivo · {status(s.status)}</h3>
            {s.status === 'approved' ? (
              <>
                <pre>{s.content}</pre>
                <Action
                  run={async () => {
                    await api(path + '/acta/generar', { method: 'POST' });
                    navigateToView('actas');
                  }}
                  success="Borrador de acta generado."
                >
                  <button>Generar borrador de acta</button>
                </Action>
              </>
            ) : (
              <>
                <Action
                  run={async (f) => {
                    await api(path + '/resumen', {
                      method: 'PATCH',
                      body: { content: f.get('content'), status: 'in_review' },
                    });
                    summary.reload();
                  }}
                >
                  <label>
                    Texto del resumen
                    <textarea name="content" required defaultValue={s.content} />
                  </label>
                  <button>Guardar y enviar a revisión</button>
                </Action>
                {s.status === 'in_review' && (
                  <Action
                    run={async () => {
                      await api(path + '/resumen/aprobar', { method: 'POST' });
                      summary.reload();
                    }}
                  >
                    <button>Aprobar resumen guardado</button>
                  </Action>
                )}
              </>
            )}
          </article>
        )}
      </Result>
    </section>
  );
}
