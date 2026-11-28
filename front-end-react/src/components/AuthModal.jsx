import React, { useState, useEffect } from 'react';
import { Lock, X, CheckCircle2 } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { authService } from '../services/api';

const DEFAULT_CREDS = {
  admin: { email: 'admin@empresa.com', pass: 'admin123', sub: 'Acceso restringido: Se requieren permisos de Administrador de SST' },
  copasst: { email: 'copasst@empresa.com', pass: 'copasst123', sub: 'Acceso comité: Verificación de Miembro del COPASST' },
  employee: { email: 'maria.gomez@empresa.com', pass: 'emp123', sub: 'Acceso a portal: Verificación de identidad de Empleado' },
};

export default function AuthModal() {
  const { authModalTargetRole, setAuthModalTargetRole, applyAuthenticatedUser } = useApp();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (authModalTargetRole) {
      const preset = DEFAULT_CREDS[authModalTargetRole] || DEFAULT_CREDS.employee;
      setEmail(preset.email);
      setPassword(preset.pass);
      setError('');
    }
  }, [authModalTargetRole]);

  if (!authModalTargetRole) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    const result = await authService.authenticate(email, password, authModalTargetRole);
    setLoading(false);

    if (!result.ok) {
      setError(result.error);
      return;
    }

    setAuthModalTargetRole(null);
    applyAuthenticatedUser(result.user);
  };

  return (
    <div
      className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-auth-title"
    >
      <div className="bg-white rounded-2xl max-w-md w-full p-6 border border-slate-200 shadow-2xl relative">
        <button
          type="button"
          onClick={() => setAuthModalTargetRole(null)}
          className="absolute top-4 right-4 text-slate-500 hover:text-slate-800 p-1.5 rounded-lg"
          aria-label="Cerrar modal de autenticación"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-brand-100 text-brand-800 flex items-center justify-center font-bold">
            <Lock className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-900" id="modal-auth-title">
              Autenticación de Acceso SG-SST
            </h3>
            <p className="text-xs text-slate-600">
              {DEFAULT_CREDS[authModalTargetRole]?.sub}
            </p>
          </div>
        </div>

        <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs text-slate-700 mb-4 space-y-1">
          <p>
            <strong className="text-slate-900">Validación de Rol (RBAC):</strong> Se verificará el perfil autorizado en la base de datos.
          </p>
          <p className="text-[11px] text-slate-500">
            Prueba: <strong>admin@empresa.com</strong> (admin123) • <strong>copasst@empresa.com</strong> (copasst123) • <strong>maria.gomez@empresa.com</strong> (emp123)
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div>
            <label htmlFor="auth-email-input" className="block font-bold text-slate-700 mb-1">
              Correo Electrónico Corporativo
            </label>
            <input
              id="auth-email-input"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border-slate-300 text-xs py-2 px-3 focus:border-brand-700 focus:ring-brand-700"
            />
          </div>
          <div>
            <label htmlFor="auth-password-input" className="block font-bold text-slate-700 mb-1">
              Contraseña de Acceso
            </label>
            <input
              id="auth-password-input"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border-slate-300 text-xs py-2 px-3 focus:border-brand-700 focus:ring-brand-700"
            />
          </div>

          {error && (
            <div className="p-2.5 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-xs font-semibold">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setAuthModalTargetRole(null)}
              className="px-4 py-2 border border-slate-300 rounded-lg text-slate-700 hover:bg-slate-100 font-semibold"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2 bg-brand-700 text-white rounded-lg font-bold hover:bg-brand-800 shadow-sm flex items-center gap-1.5"
            >
              <CheckCircle2 className="w-4 h-4" />
              {loading ? 'Verificando...' : 'Verificar y Conectar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
