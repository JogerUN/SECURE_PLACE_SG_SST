import React, { useEffect, useState } from 'react';
import { useApp, roleNames } from '../context/AppContext';
import { api, attachment } from '../services/api';
import { Action, Result, useResource, stamp } from '../components/ApiUI';

function Preview({ path, photo = false }) {
  const [url, setUrl] = useState(''),
    [error, setError] = useState('');
  useEffect(() => {
    let active = true,
      objectUrl;
    const controller = new AbortController();
    api(path, { blob: true, signal: controller.signal })
      .then((b) => {
        if (active) {
          objectUrl = URL.createObjectURL(b);
          setUrl(objectUrl);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [path]);
  if (error) return <p role="alert">{error}</p>;
  if (!url) return <p>Cargando archivo…</p>;
  return photo ? (
    <img src={url} alt="Foto de perfil" className="w-24 h-24 rounded-full object-cover" />
  ) : (
    <iframe src={url} title="Ficha de empleado" className="w-full h-96" />
  );
}
const labels = {
  datos_sociodemograficos: 'Datos sociodemográficos',
  datos_salud: 'Salud ocupacional',
  contrato_modalidad: 'Contrato y modalidad',
  arl_info: 'Afiliación ARL',
  datos_psicosociales: 'Riesgo psicosocial',
};
export function ProfileSheet({ path, own = false }) {
  const resource = useResource(path),
    [pdf, setPdf] = useState(false);
  return (
    <Result resource={resource} missing="Todavía no hay una ficha de empleado para esta cuenta.">
      {(p) => (
        <section>
          <h2>
            {p.nombres} {p.apellidos}
          </h2>
          <p>
            {p.cargo} · {p.correo}
          </p>
          <p>Cédula: {p.cedula}</p>
          {p.foto_disponible && <Preview path={path + '/photo'} photo />}
          <div className="cards">
            {Object.entries(labels).map(([k, title]) => (
              <article key={k}>
                <h3>{title}</h3>
                <dl>
                  {Object.entries(p[k] || {})
                    .filter(([, v]) => v !== null)
                    .map(([field, v]) => (
                      <React.Fragment key={field}>
                        <dt>{field.replaceAll('_', ' ')}</dt>
                        <dd>{String(v)}</dd>
                      </React.Fragment>
                    ))}
                </dl>
                {!p[k] && 'Sin registrar'}
              </article>
            ))}
          </div>
          <h3>Capacitaciones registradas</h3>
          {p.capacitaciones_registradas.length ? (
            p.capacitaciones_registradas.map((t) => (
              <p key={t.id}>
                {t.title} · {stamp(t.starts_at)}
              </p>
            ))
          ) : (
            <p>Sin registros.</p>
          )}
          <button onClick={() => setPdf(!pdf)}>{pdf ? 'Cerrar ficha PDF' : 'Ver ficha PDF'}</button>
          {pdf && <Preview path={path + '/pdf'} />}
          <details>
            <summary>Editar ficha</summary>
            <Action
              success="Ficha actualizada."
              run={async (f) => {
                const body = own
                  ? { datos_salud: { alergias_relevantes: f.get('allergies') } }
                  : Object.fromEntries(f);
                await api(path, { method: 'PATCH', body });
                resource.reload();
              }}
            >
              {own ? (
                <label>
                  Alergias relevantes
                  <textarea
                    name="allergies"
                    maxLength="5000"
                    defaultValue={p.datos_salud?.alergias_relevantes || ''}
                  />
                </label>
              ) : (
                ['nombres', 'apellidos', 'cedula', 'cargo'].map((k) => (
                  <label key={k}>
                    {k}
                    <input name={k} required defaultValue={p[k] || ''} />
                  </label>
                ))
              )}
              <button>Guardar cambios</button>
            </Action>
            <Action
              success="Foto actualizada."
              run={async (f) => {
                await api(path + '/photo', { method: 'PUT', body: attachment(f.get('photo')) });
                resource.reload();
              }}
            >
              <label>
                Foto JPEG o PNG
                <input required type="file" name="photo" accept="image/png,image/jpeg" />
              </label>
              <button>Actualizar foto</button>
            </Action>
          </details>
        </section>
      )}
    </Result>
  );
}
export default function PerfilPage() {
  const { currentUser: u, clear } = useApp();
  return (
    <div className="live">
      <h1>Mi perfil</h1>
      <p>
        {u.full_name} · {roleNames[u.role]} · {u.email}
      </p>
      {['admin', 'employee'].includes(u.role) && <ProfileSheet path="/employees/me" own />}
      <section>
        <details>
          <summary>Cambiar contraseña</summary>
          <Action
            run={async (f) => {
              await api('/auth/password', { method: 'PUT', body: Object.fromEntries(f) });
              clear();
            }}
          >
            <label>
              Contraseña actual
              <input type="password" name="current_password" required autoComplete="current-password" />
            </label>
            <label>
              Nueva contraseña
              <input
                type="password"
                name="new_password"
                required
                minLength="12"
                autoComplete="new-password"
              />
            </label>
            <p>Al guardar deberá iniciar sesión de nuevo.</p>
            <button>Guardar contraseña</button>
          </Action>
        </details>
      </section>
    </div>
  );
}
