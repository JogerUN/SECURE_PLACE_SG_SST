import React from 'react';
import { CheckCircle2, AlertTriangle } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function ToastBanner() {
  const { toast } = useApp();
  if (!toast) return null;

  const isWarn = toast.type === 'warning';

  return (
    <div
      role="status"
      aria-live="polite"
      className={`fixed bottom-5 left-1/2 -translate-x-1/2 z-[80] px-4 py-2.5 rounded-xl shadow-xl border text-xs font-bold flex items-center gap-2 max-w-md ${
        isWarn
          ? 'bg-amber-50 border-amber-300 text-amber-900'
          : 'bg-emerald-900 border-emerald-700 text-white'
      }`}
    >
      {isWarn ? (
        <AlertTriangle className="w-4 h-4 flex-shrink-0" />
      ) : (
        <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-300" />
      )}
      <span>{toast.message}</span>
    </div>
  );
}
