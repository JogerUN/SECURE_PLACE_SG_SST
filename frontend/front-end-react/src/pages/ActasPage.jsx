import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { Action, PrivateFile, Result, status, useResource } from '../components/ApiUI';

function KeyEnrollment() {
  const { currentUser } = useApp();
  const [key, setKey] = useState('');
  return (
    <details>
      <summary>Registrar clave pública de firma</summary>
      <Action
        reset
        success="Clave pública vinculada."
        run={(f) => api('/reuniones/firmas/claves', { method: 'POST', body: Object.fromEntries(f) })}
      >
        <label>
          Clave pública Ed25519 (hex)
          <input
            name="public_key"
            value={key}
            onChange={(e) => setKey(e.target.value)}
            pattern="[0-9a-f]{64}"
            required
          />
        </label>
        {key.length === 64 && (
          <>
            <p>
              Firme este mensaje UTF-8 con su herramienta de firma, incluido el salto de línea final.
            </p>
            <pre>
              {'Secure Place COPASST/key/v1\nuser=' + currentUser.id + '\npublic_key=' + key + '\n'}
            </pre>
          </>
        )}
        <label>
          Prueba firmada (hex)
          <input name="proof" pattern="[0-9a-f]{128}" required />
        </label>
        <label>
          Contraseña actual
          <input type="password" name="password" required autoComplete="current-password" />
        </label>
        <button>Registrar clave</button>
      </Action>
    </details>
  );
}
function PagePreview({ path }) {
  const [page, setPage] = useState(1),
    [src, setSrc] = useState(''),
    [error, setError] = useState('');
  useEffect(() => {
    const ctl = new AbortController();
    let url;
    setSrc('');
    setError('');
    api(path + '/paginas/' + page, { blob: true, signal: ctl.signal })
      .then((b) => {
        if (!ctl.signal.aborted) {
          url = URL.createObjectURL(b);
          setSrc(url);
        }
      })
      .catch((e) => {
        if (!ctl.signal.aborted) setError(e.message);
      });
    return () => {
      ctl.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [page, path]);
  return (
    <article>
      <div className="row">
        <button disabled={page === 1} onClick={() => setPage(page - 1)}>
          Anterior
        </button>
        Página {page}
        <button disabled={!!error} onClick={() => setPage(page + 1)}>
          Siguiente
        </button>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : src ? (
        <img alt={'Acta oficial, página ' + page} src={src} />
      ) : (
        <p>Cargando página…</p>
      )}
    </article>
  );
}
function Official({ path, manager }) {
  const doc = useResource(path),
    { currentRole } = useApp(),
    [preview, showPreview] = useState(false);
  if (doc.error?.status === 404)
    return manager ? (
      <Action
        run={async () => {
          await api(path + '/preparar', { method: 'POST' });
          doc.reload();
        }}
      >
        <button>Preparar expediente y solicitar firmas</button>
      </Action>
    ) : (
      <p>Expediente todavía no disponible para su cuenta.</p>
    );
  return (
    <Result resource={doc}>
      {(v) => (
        <article>
          <h3>Expediente oficial</h3>
          <p>
            {v.status === 'formalized'
              ? 'Formalizado'
              : v.status === 'ready_to_finalize'
                ? 'Listo para formalizar'
                : 'En firma'}{' '}
            · {v.signatures.length} firmas · {v.missing_signer_ids.length} pendientes
          </p>
          <button onClick={() => showPreview(!preview)}>Ver páginas del acta</button>
          {preview && <PagePreview path={path} />}
          {v.message_to_sign && (
            <details>
              <summary>Firmar esta edición</summary>
              <p>Verifique el documento y firme el siguiente mensaje exacto con su clave registrada.</p>
              <pre>{v.message_to_sign}</pre>
              <Action
                run={async (f) => {
                  await api(path + '/firmas', { method: 'POST', body: Object.fromEntries(f) });
                  doc.reload();
                }}
              >
                <label>
                  Clave pública (hex)
                  <input required name="public_key" pattern="[0-9a-f]{64}" />
                </label>
                <label>
                  Firma Ed25519 (hex)
                  <input required name="signature" pattern="[0-9a-f]{128}" />
                </label>
                <button>Registrar mi firma</button>
              </Action>
            </details>
          )}
          {manager && v.status === 'ready_to_finalize' && (
            <Action
              run={async () => {
                await api(path + '/formalizar', { method: 'POST' });
                doc.reload();
              }}
            >
              <button>Formalizar acta</button>
            </Action>
          )}
          {currentRole === 'admin' && v.status === 'formalized' && (
            <>
              <PrivateFile path={path + '/descargar'} name={'acta-' + v.version + '.pdf'}>
                Descargar PDF oficial
              </PrivateFile>
              <PrivateFile
                path={path + '/descargar?formato=expediente'}
                name={'expediente-' + v.version + '.zip'}
              >
                Descargar expediente
              </PrivateFile>
            </>
          )}
        </article>
      )}
    </Result>
  );
}
function Tasks({ path, editable }) {
  const tasks = useResource(path + '/tareas');
  return (
    <Result resource={tasks} empty="Sin compromisos estructurados.">
      {(rows) =>
        rows.map((t) => (
          <div key={t.id}>
            <p>
              {t.completed ? 'Completada' : 'Pendiente'} · {t.description}
            </p>
            {editable && (
              <Action
                run={async () => {
                  await api(path + '/tareas/' + t.id, {
                    method: 'PATCH',
                    body: { completed: !t.completed },
                  });
                  tasks.reload();
                }}
              >
                <button>{t.completed ? 'Reabrir' : 'Completar tarea'}</button>
              </Action>
            )}
          </div>
        ))
      }
    </Result>
  );
}
function Suggestions({ path }) {
  const notes = useResource(path + '/sugerencias');
  return (
    <Result resource={notes} empty="Sin sugerencias.">
      {(rows) => rows.map((n) => <p key={n.id}>{n.content}</p>)}
    </Result>
  );
}
export default function ActasPage() {
  const { currentRole } = useApp(),
    manager = ['admin', 'secretary'].includes(currentRole);
  const list = useResource('/reuniones/actas'),
    [id, setId] = useState(null),
    [create, setCreate] = useState(false);
  const meetings = useResource(create ? '/reuniones' : null);
  return (
    <div className="live">
      <h1>Actas COPASST</h1>
      {['secretary', 'copasst_member'].includes(currentRole) && <KeyEnrollment />}
      {manager && (
        <button className="primary" onClick={() => setCreate(!create)}>
          Crear borrador manual
        </button>
      )}
      {create && (
        <section>
          <Result resource={meetings}>
            {(rows) => (
              <Action
                success="Borrador creado."
                run={async (f) => {
                  const a = await api('/reuniones/actas', {
                    method: 'POST',
                    body: { meeting_id: Number(f.get('meeting_id')), content: f.get('content') },
                  });
                  setCreate(false);
                  setId(a.id);
                  list.reload();
                }}
              >
                <label>
                  Reunión
                  <select name="meeting_id" required>
                    {rows.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Contenido
                  <textarea name="content" required />
                </label>
                <button>Crear acta</button>
              </Action>
            )}
          </Result>
        </section>
      )}
      <Result resource={list} empty="Sin actas disponibles.">
        {(rows) =>
          rows.map((a) => {
            const path = '/reuniones/actas/' + a.id;
            return (
              <article key={a.id}>
                <h3>
                  Acta {a.id} · Reunión {a.meeting_id}
                </h3>
                <p>{status(a.status)}</p>
                <button onClick={() => setId(id === a.id ? null : a.id)}>
                  {id === a.id ? 'Cerrar' : 'Abrir acta'}
                </button>
                {id === a.id && (
                  <>
                    <pre>{a.content}</pre>
                    {manager && a.status !== 'approved' && (
                      <>
                        <Action
                          run={async (f) => {
                            await api(path, {
                              method: 'PATCH',
                              body: { content: f.get('content'), status: 'in_review' },
                            });
                            list.reload();
                          }}
                        >
                          <label>
                            Texto revisado
                            <textarea required name="content" defaultValue={a.content} />
                          </label>
                          <button>Guardar para revisión</button>
                        </Action>
                        {a.status === 'in_review' && (
                          <Action
                            run={async () => {
                              await api(path + '/aprobar', { method: 'POST' });
                              list.reload();
                            }}
                          >
                            <button>Aprobar texto guardado</button>
                          </Action>
                        )}
                        <Suggestions path={path} />
                      </>
                    )}
                    <Tasks path={path} editable={manager && a.status === 'approved'} />
                    {a.status === 'approved' && <Official path={path + '/oficial'} manager={manager} />}
                  </>
                )}
              </article>
            );
          })
        }
      </Result>
    </div>
  );
}
