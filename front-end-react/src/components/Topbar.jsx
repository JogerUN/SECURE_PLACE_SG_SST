import React, { useState, useEffect, useRef } from 'react';
import { Bell, Menu } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function Topbar({ onOpenMobileMenu }) {
  const {
    currentRole,
    currentUser,
    userPhotoUrl,
    setAuthModalTargetRole,
    navigateToView,
  } = useApp();

  const [notifOpen, setNotifOpen] = useState(false);
  const notifRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const requestRole = (role) => {
    if (role !== currentRole) {
      setAuthModalTargetRole(role);
    }
  };

  return (
    <header
      data-purpose="topbar-header"
      className="h-16 bg-white border-b border-slate-200 px-3 sm:px-6 flex items-center justify-between flex-shrink-0 z-20 shadow-xs gap-2"
    >
      {/* Left: Mobile Menu + Greeting */}
      <div className="flex items-center gap-2 sm:gap-3 min-w-0">
        <button
          type="button"
          id="mobile-menu-btn"
          aria-label="Abrir menú"
          onClick={onOpenMobileMenu}
          className="lg:hidden p-2 rounded-lg text-slate-700 hover:bg-slate-100 flex-shrink-0"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="min-w-0">
          <h1
            id="user-greeting"
            className="text-sm sm:text-base font-bold text-slate-900 leading-tight truncate"
          >
            {currentUser.greeting}
          </h1>
          <p id="user-role-label" className="text-[11px] sm:text-xs text-slate-600 font-medium truncate">
            {currentUser.roleLabel}
          </p>
        </div>
      </div>

      {/* Right: Role Switcher + Notifications + Profile */}
      <div className="flex items-center gap-2 sm:gap-4 flex-shrink-0">
        {/* Role Switcher (p07: Admin, Miembro COPASST, Empleado) */}
        <div
          role="group"
          aria-label="Selector de Rol de Usuario"
          className="hidden md:flex items-center bg-slate-100 p-1 rounded-lg border border-slate-300"
        >
          {[
            { id: 'admin', label: 'Administrador' },
            { id: 'copasst', label: 'COPASST' },
            { id: 'employee', label: 'Empleado' },
          ].map((r) => (
            <button
              key={r.id}
              type="button"
              aria-pressed={currentRole === r.id}
              onClick={() => requestRole(r.id)}
              className={`px-2.5 py-1.5 text-xs font-bold rounded-md transition-colors ${
                currentRole === r.id
                  ? 'bg-white text-brand-800 shadow-xs ring-1 ring-slate-200'
                  : 'text-slate-700 hover:text-slate-950'
              }`}
            >
              {r.label}
            </button>
          ))}
        </div>

        {/* Compact Role Switcher on Mobile */}
        <select
          aria-label="Cambiar rol en móvil"
          value={currentRole}
          onChange={(e) => requestRole(e.target.value)}
          className="md:hidden text-xs font-bold rounded-lg border-slate-300 py-1.5 pl-2 pr-7 bg-slate-50 text-slate-800"
        >
          <option value="admin">Admin</option>
          <option value="copasst">COPASST</option>
          <option value="employee">Empleado</option>
        </select>

        {/* p06: Responsive Notification Bell (never overflows mobile screen) */}
        <div className="relative" ref={notifRef}>
          <button
            type="button"
            id="notif-toggle-btn"
            aria-label="Ver 2 notificaciones nuevas"
            aria-expanded={notifOpen}
            onClick={() => setNotifOpen((o) => !o)}
            className="p-2 text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-full relative transition-colors"
          >
            <Bell className="w-5 h-5" />
            <span className="absolute top-1.5 right-1.5 w-2.5 h-2.5 bg-rose-600 border-2 border-white rounded-full" />
          </button>

          {notifOpen && (
            <div
              id="notif-menu"
              className="fixed inset-x-4 top-16 sm:absolute sm:inset-auto sm:right-0 sm:top-auto sm:mt-2 sm:w-80 bg-white rounded-xl shadow-2xl border border-slate-200 py-2 z-50"
            >
              <div className="px-4 py-2 border-b border-slate-100 font-bold text-xs text-slate-700 uppercase tracking-wider flex items-center justify-between">
                <span>Alertas SG-SST Prioritarias</span>
                <button
                  type="button"
                  onClick={() => setNotifOpen(false)}
                  className="text-[11px] text-brand-800 font-bold sm:hidden"
                >
                  Cerrar
                </button>
              </div>
              <div className="divide-y divide-slate-100 max-h-64 overflow-y-auto">
                <button
                  type="button"
                  onClick={() => {
                    navigateToView('autorreporte');
                    setNotifOpen(false);
                  }}
                  className="w-full block px-4 py-2.5 hover:bg-slate-50 text-left"
                >
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-amber-500 flex-shrink-0" />
                    <p className="text-xs font-bold text-slate-800">
                      Nuevo autorreporte radicado #AR-104
                    </p>
                  </div>
                  <p className="text-[11px] text-slate-600 pl-4 mt-0.5">
                    Reporte de condición insegura en Bodega Central.
                  </p>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    navigateToView(currentRole === 'admin' ? 'reuniones' : 'dashboard');
                    setNotifOpen(false);
                  }}
                  className="w-full block px-4 py-2.5 hover:bg-slate-50 text-left"
                >
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-brand-600 flex-shrink-0" />
                    <p className="text-xs font-bold text-slate-800">
                      Reunión COPASST programada
                    </p>
                  </div>
                  <p className="text-[11px] text-slate-600 pl-4 mt-0.5">
                    Comité ordinario mensual (09:00 AM - 11:00 AM).
                  </p>
                </button>
              </div>
            </div>
          )}
        </div>

        {/* User Profile Avatar Pill */}
        <button
          type="button"
          onClick={() => navigateToView('perfil')}
          title="Ver mi Perfil de Usuario"
          className="flex items-center gap-2 border-l border-slate-200 pl-2 sm:pl-3 cursor-pointer group text-left"
        >
          <div className="relative flex-shrink-0">
            <div
              id="user-avatar"
              className="w-9 h-9 rounded-full bg-brand-700 text-white font-bold text-xs flex items-center justify-center border-2 border-white shadow-sm group-hover:ring-2 group-hover:ring-brand-700 transition-all overflow-hidden"
            >
              {userPhotoUrl ? (
                <img src={userPhotoUrl} alt="Foto perfil" className="w-full h-full object-cover" />
              ) : (
                currentUser.initials
              )}
            </div>
            <span className="bottom-0 right-0 absolute w-2.5 h-2.5 bg-emerald-600 border-2 border-white rounded-full" />
          </div>
          <div className="hidden md:flex flex-col text-left">
            <span className="text-xs font-bold text-slate-900 group-hover:text-brand-800 transition-colors">
              {currentUser.shortName}
            </span>
            <span className="text-[10px] text-slate-500 font-medium">Ver Perfil</span>
          </div>
        </button>
      </div>
    </header>
  );
}
