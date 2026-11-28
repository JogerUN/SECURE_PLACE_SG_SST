import React from 'react';
import {
  Home,
  LayoutDashboard,
  User,
  Users,
  UsersRound,
  FileText,
  BookOpen,
  ClipboardCheck,
  Menu,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';

const NAV_ADMIN = [
  { id: 'landing', label: 'Inicio (Portal)', icon: Home },
  { id: 'dashboard', label: 'Panel de control', icon: LayoutDashboard },
  { id: 'perfil', label: 'Mi Perfil', icon: User },
  { id: 'empleados', label: 'Empleados', icon: Users },
  { id: 'reuniones', label: 'Reuniones COPASST', icon: UsersRound },
  { id: 'actas', label: 'Actas', icon: FileText },
  { id: 'capacitaciones', label: 'Capacitaciones', icon: BookOpen },
  { id: 'autorreporte', label: 'Autorreporte', icon: ClipboardCheck },
];

// p07: Miembro del COPASST can view Actas (read-only/no print) + general employee views
const NAV_COPASST = [
  { id: 'landing', label: 'Inicio (Portal)', icon: Home },
  { id: 'dashboard', label: 'Panel de control', icon: LayoutDashboard },
  { id: 'perfil', label: 'Mi Perfil', icon: User },
  { id: 'actas', label: 'Actas COPASST', icon: FileText },
  { id: 'autorreporte', label: 'Mi Autorreporte', icon: ClipboardCheck },
];

// p01 & p07: "Panel de control" instead of "Mi dashboard"; regular employees do not see Actas
const NAV_EMPLOYEE = [
  { id: 'landing', label: 'Inicio (Portal)', icon: Home },
  { id: 'dashboard', label: 'Panel de control', icon: LayoutDashboard },
  { id: 'perfil', label: 'Mi Perfil', icon: User },
  { id: 'autorreporte', label: 'Mi Autorreporte', icon: ClipboardCheck },
];

export default function Sidebar({ expanded, setExpanded, mobileOpen, setMobileOpen }) {
  const { currentRole, currentView, navigateToView } = useApp();

  const items =
    currentRole === 'admin'
      ? NAV_ADMIN
      : currentRole === 'copasst'
      ? NAV_COPASST
      : NAV_EMPLOYEE;

  const handleNav = (id) => {
    navigateToView(id);
    setMobileOpen(false);
  };

  return (
    <>
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-slate-900/50 z-30 lg:hidden"
          onClick={() => setMobileOpen(false)}
          aria-hidden="true"
        />
      )}

      <aside
        id="main-sidebar"
        aria-label="Navegación principal"
        style={{ backgroundColor: '#fbf5e5' }}
        className={`fixed inset-y-0 left-0 lg:static z-40 text-slate-800 border-r border-slate-200 flex flex-col flex-shrink-0 transition-all duration-300 overflow-hidden ${
          expanded ? 'w-64' : 'w-20'
        } ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}
      >
        {/* Header & Logo */}
        <div className="p-4 border-b border-slate-200/70 flex flex-col gap-2 relative">
          <div
            id="sidebar-header-controls"
            className={`flex items-center w-full ${expanded ? 'justify-between lg:justify-end' : 'justify-center'}`}
          >
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              aria-label="Cerrar menú móvil"
              className="lg:hidden p-2 rounded-lg text-slate-800 hover:bg-slate-200/80"
            >
              <X className="w-5 h-5" />
            </button>

            <button
              type="button"
              id="sidebar-toggle-btn"
              aria-expanded={expanded}
              aria-controls="sidebar-nav-container"
              aria-label={expanded ? 'Contraer menú principal' : 'Expandir menú principal'}
              title={expanded ? 'Contraer menú' : 'Expandir menú'}
              onClick={() => setExpanded((e) => !e)}
              className="hidden lg:flex p-2 rounded-lg text-slate-800 hover:bg-slate-200/80 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-700 transition-colors cursor-pointer items-center justify-center"
            >
              <Menu className="w-5 h-5 flex-shrink-0" />
            </button>
          </div>

          {expanded && (
            <div
              id="sidebar-logo-wrapper"
              className="flex items-center justify-center w-full px-2 py-1 transition-all duration-300"
            >
              <img
                src="/logo_secure_place.svg"
                alt="Secure Place Logo"
                className="h-24 w-auto max-w-full object-contain mix-blend-multiply transition-all duration-300"
              />
            </div>
          )}
        </div>

        {/* Navigation Links */}
        <nav
          id="sidebar-nav-container"
          className="flex-1 overflow-y-auto overflow-x-hidden px-3 py-4 space-y-1"
        >
          {items.map((item) => {
            const Icon = item.icon;
            const isActive = currentView === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNav(item.id)}
                title={item.label}
                aria-label={item.label}
                aria-current={isActive ? 'page' : 'false'}
                className={`nav-item w-full flex items-center ${
                  expanded ? 'justify-start gap-3' : 'justify-center'
                } px-3 py-2.5 rounded-xl text-xs transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-brand-700 text-white font-bold shadow-xs'
                    : 'text-slate-800 hover:bg-slate-200/80 hover:text-slate-950 font-semibold'
                }`}
              >
                <Icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                {expanded && <span className="sidebar-label truncate">{item.label}</span>}
              </button>
            );
          })}
        </nav>

        {/* Compliance Footer */}
        {expanded && (
          <div
            id="sidebar-footer"
            className="p-4 border-t border-slate-200/80 bg-black/5 transition-all duration-300"
          >
            <div className="flex items-center justify-between text-xs mb-1.5">
              <span className="font-bold text-slate-900">Cumplimiento Legal</span>
              <span className="font-bold text-brand-800">94.2%</span>
            </div>
            <div className="w-full bg-slate-300/80 rounded-full h-1.5 overflow-hidden">
              <div className="bg-brand-700 h-1.5 rounded-full" style={{ width: '94.2%' }} />
            </div>
            <div className="mt-2 flex items-center justify-between text-[11px] font-semibold text-slate-900">
              <span>Estándares mínimos</span>
              <span className="text-emerald-700 font-bold">Conforme</span>
            </div>
          </div>
        )}
      </aside>
    </>
  );
}
