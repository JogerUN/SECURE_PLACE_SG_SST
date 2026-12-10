import React, { useState } from 'react';
import { api } from '../services/api';
import { Action, Result, useResource } from '../components/ApiUI';
import { ProfileSheet } from './PerfilPage';
export default function EmpleadosPage() {
  const [q, setQ] = useState(''),
    [id, setId] = useState(null),
    [create, setCreate] = useState(false);
  const employees = useResource('/employees?q=' + encodeURIComponent(q)),
    users = useResource(create ? '/users' : null);
  return (
    <div className="live">
      <h1>Directorio de empleados</h1>
      <div className="row">
        <label>
          Buscar por nombre, cédula o cargo
          <input
            type="search"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setId(null);
            }}
          />
        </label>
        <button onClick={() => setCreate(!create)}>Crear ficha</button>
      </div>
      {create && (
        <section>
          <Result resource={users}>
            {(rows) => (
              <Action
                success="Ficha creada."
                run={async (f) => {
                  const payload = Object.fromEntries(f);
                  payload.user_id = Number(payload.user_id);
                  await api('/employees', { method: 'POST', body: payload });
                  setCreate(false);
                  employees.reload();
                }}
              >
                <label>
                  Cuenta
                  <select name="user_id" required>
                    <option value="">Seleccionar</option>
                    {rows
                      .filter((u) => u.is_active)
                      .map((u) => (
                        <option value={u.id} key={u.id}>
                          {u.full_name} · {u.email}
                        </option>
                      ))}
                  </select>
                </label>
                {['nombres', 'apellidos', 'cedula', 'cargo'].map((k) => (
                  <label key={k}>
                    {k}
                    <input name={k} required />
                  </label>
                ))}
                <button>Registrar ficha</button>
              </Action>
            )}
          </Result>
        </section>
      )}
      <Result resource={employees} empty="Sin fichas para esta búsqueda.">
        {(rows) => (
          <section>
            {rows.map((p) => (
              <p key={p.id_empleado}>
                <button onClick={() => setId(p.id_empleado)}>
                  {p.nombres} {p.apellidos}
                </button>{' '}
                · {p.cargo}
              </p>
            ))}
          </section>
        )}
      </Result>
      {id && <ProfileSheet key={id} path={'/employees/' + id} />}
    </div>
  );
}
