import React from 'react';
import { useApp } from '../context/AppContext';
import { Action } from './ApiUI';
export default function AuthModal() {
  const { login } = useApp();
  return (
    <main className="min-h-screen grid place-items-center bg-subtle-watermark p-4">
      <section className="live m3-surface w-full max-w-md p-8">
        <img src="/logo_secure_place_relleno.svg" alt="Secure Place" className="h-20 mx-auto mb-5" />
        <h1>Iniciar sesión</h1>
        <p>Portal de Seguridad y Salud en el Trabajo</p>
        <Action run={(f) => login(f.get('email').trim(), f.get('password'))}>
          <label>
            Correo electrónico
            <input name="email" type="email" autoComplete="username" required />
          </label>
          <label>
            Contraseña
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          <button className="primary">Ingresar</button>
        </Action>
      </section>
    </main>
  );
}
