import React from 'react';
import { ClipboardCheck, CalendarDays, UserRound } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function LandingPage() {
  const { currentUser, navigateToView, setReportModalOpen } = useApp();
  return (
    <div className="live">
      <section className="bg-subtle-watermark p-6">
        <img src="/logo_secure_place_relleno.svg" alt="Secure Place" className="h-24" />
        <h1>Bienvenido, {currentUser.full_name}</h1>
        <p>Portal de Seguridad y Salud en el Trabajo</p>
      </section>
      <div className="cards">
        {[
          [CalendarDays, 'Panel de control', 'Consultar el calendario de actividades.', 'dashboard'],
          [
            ClipboardCheck,
            'Radicar autorreporte',
            'Registrar un incidente, una condición insegura o una incapacidad.',
            'autorreporte',
          ],
          [UserRound, 'Mi perfil', 'Consultar los datos de la cuenta.', 'perfil'],
        ].map(([Icon, title, description, view]) => (
          <article key={view}>
            <Icon aria-hidden size={24} />
            <h2>{title}</h2>
            <p>{description}</p>
            <button
              onClick={() => {
                if (view === 'autorreporte') setReportModalOpen(true);
                navigateToView(view);
              }}
            >
              {title}
            </button>
          </article>
        ))}
      </div>
    </div>
  );
}
