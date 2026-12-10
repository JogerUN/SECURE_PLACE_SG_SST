import React, { useState } from 'react';
import { AppProvider, useApp } from './context/AppContext';
import Sidebar from './components/Sidebar';
import Topbar from './components/Topbar';
import AuthModal from './components/AuthModal';

import ToastBanner from './components/ToastBanner';

import LandingPage from './pages/LandingPage';
import DashboardPage from './pages/DashboardPage';
import PerfilPage from './pages/PerfilPage';
import EmpleadosPage from './pages/EmpleadosPage';
import ReunionesPage from './pages/ReunionesPage';
import ActasPage from './pages/ActasPage';
import CapacitacionesPage from './pages/CapacitacionesPage';
import AutorreportePage from './pages/AutorreportePage';

function AppShell() {
  const { currentView, currentUser, checking } = useApp();
  const [sidebarExpanded, setSidebarExpanded] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  if (checking) return <main role="status">Comprobando sesión…</main>;
  if (!currentUser) return <AuthModal />;

  const renderView = () => {
    switch (currentView) {
      case 'landing':
        return <LandingPage />;
      case 'dashboard':
        return <DashboardPage />;
      case 'perfil':
        return <PerfilPage />;
      case 'empleados':
        return <EmpleadosPage />;
      case 'reuniones':
        return <ReunionesPage />;
      case 'actas':
        return <ActasPage />;
      case 'capacitaciones':
        return <CapacitacionesPage />;
      case 'autorreporte':
        return <AutorreportePage />;
      default:
        return <LandingPage />;
    }
  };

  return (
    <div className="flex h-screen overflow-hidden" data-purpose="app-shell">
      <Sidebar
        expanded={sidebarExpanded}
        setExpanded={setSidebarExpanded}
        mobileOpen={mobileMenuOpen}
        setMobileOpen={setMobileMenuOpen}
      />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Topbar onOpenMobileMenu={() => setMobileMenuOpen(true)} />

        <main
          id="main-content-viewport"
          data-purpose="main-router-viewport"
          className="flex-1 overflow-y-auto p-4 md:p-6"
          style={{ backgroundColor: 'rgb(252, 249, 244)' }}
        >
          {renderView()}
        </main>
      </div>

      <ToastBanner />
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <AppShell />
    </AppProvider>
  );
}
