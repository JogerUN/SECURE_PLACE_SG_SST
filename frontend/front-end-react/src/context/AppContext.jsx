import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, session } from '../services/api';

const Context = createContext(null);
export const roleNames = {
  admin: 'Administrador',
  employee: 'Empleado',
  secretary: 'Secretario COPASST',
  copasst_member: 'Miembro COPASST',
};
export function AppProvider({ children }) {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(Boolean(session.get()));
  const [currentView, setView] = useState('dashboard');
  const [toast, setToast] = useState(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);
  function clear() {
    session.clear();
    setUser(null);
    setView('dashboard');
    setToast(null);
    setReportModalOpen(false);
    setChecking(false);
  }
  useEffect(() => {
    const controller = new AbortController();
    window.addEventListener('session-expired', clear);
    if (session.get())
      api('/users/me', { signal: controller.signal })
        .then(setUser)
        .catch(() => {
          if (!controller.signal.aborted) clear();
        })
        .finally(() => {
          if (!controller.signal.aborted) setChecking(false);
        });
    return () => {
      controller.abort();
      window.removeEventListener('session-expired', clear);
    };
  }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(t);
  }, [toast]);
  async function login(email, password) {
    const { access_token } = await api('/auth/login', {
      method: 'POST',
      body: { email, password },
      token: null,
    });
    const identity = await api('/users/me', { token: access_token });
    session.set(access_token);
    setUser(identity);
    setView('dashboard');
  }
  async function logout() {
    try {
      await api('/auth/session', { method: 'DELETE' });
    } finally {
      clear();
    }
  }
  function navigateToView(view) {
    setView(view);
    window.scrollTo(0, 0);
  }
  return (
    <Context.Provider
      value={{
        currentUser: user && { ...user, fullName: user.full_name },
        currentRole: user?.role,
        checking,
        login,
        logout,
        clear,
        currentView,
        navigateToView,
        toast,
        showToast: (message, type = 'success') => setToast({ message, type }),
        reportModalOpen,
        setReportModalOpen,
      }}
    >
      {children}
    </Context.Provider>
  );
}
export const useApp = () => useContext(Context);
