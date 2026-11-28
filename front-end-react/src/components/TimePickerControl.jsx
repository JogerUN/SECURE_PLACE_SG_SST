import React, { useState } from 'react';
import { Clock, X, Check } from 'lucide-react';

const PRESET_HOURS = [
  '07:00 AM', '07:30 AM', '08:00 AM', '08:30 AM',
  '09:00 AM', '09:30 AM', '10:00 AM', '10:30 AM',
  '11:00 AM', '11:30 AM', '12:00 PM', '01:00 PM',
  '02:00 PM', '02:30 PM', '03:00 PM', '03:30 PM',
  '04:00 PM', '04:30 PM', '05:00 PM', '06:00 PM',
];

/**
 * p04 (Capacitaciones / Reuniones):
 * Intuitive time selector with quick circular/pill presets, slider-like step,
 * and an explicit "X" button to close cleanly.
 */
export default function TimePickerControl({ label, value, onChange, id }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="relative">
      <label htmlFor={id} className="block font-bold text-slate-700 mb-1 text-xs">
        {label}
      </label>
      <button
        id={id}
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:border-brand-700 focus:ring-2 focus:ring-brand-700 transition-colors"
      >
        <span className="flex items-center gap-2">
          <Clock className="w-4 h-4 text-brand-700" />
          {value || 'Seleccionar hora'}
        </span>
        <span className="text-[10px] text-brand-700 font-semibold">Cambiar</span>
      </button>

      {open && (
        <div
          className="fixed inset-0 z-[70] bg-slate-900/40 backdrop-blur-[1px] flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
          aria-label={`Selector de ${label}`}
        >
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-sm p-5">
            <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-200">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-brand-700" />
                <h4 className="text-sm font-bold text-slate-900">{label}</h4>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Cerrar selector de hora"
                className="p-1.5 rounded-full bg-slate-100 hover:bg-rose-100 text-slate-700 hover:text-rose-800 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-[11px] text-slate-600 mb-3">
              Seleccione la hora o ajuste manualmente el horario exacto:
            </p>

            {/* Quick interactive pill grid */}
            <div className="grid grid-cols-4 gap-1.5 max-h-48 overflow-y-auto pr-1 mb-4">
              {PRESET_HOURS.map((hr) => {
                const active = value === hr;
                return (
                  <button
                    key={hr}
                    type="button"
                    onClick={() => {
                      onChange(hr);
                      setOpen(false);
                    }}
                    className={`py-2 px-1 rounded-xl text-[11px] font-bold transition-all ${
                      active
                        ? 'bg-brand-700 text-white shadow-sm ring-2 ring-brand-700/30'
                        : 'bg-slate-100 text-slate-800 hover:bg-brand-50 hover:text-brand-800'
                    }`}
                  >
                    {hr}
                  </button>
                );
              })}
            </div>

            <div className="flex items-center gap-2 pt-3 border-t border-slate-100">
              <input
                type="text"
                value={value}
                onChange={(e) => onChange(e.target.value)}
                placeholder="Ej: 08:15 AM"
                className="flex-1 rounded-lg border-slate-300 text-xs py-1.5 px-2.5"
              />
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="px-3 py-1.5 rounded-lg bg-brand-700 text-white text-xs font-bold hover:bg-brand-800 flex items-center gap-1"
              >
                <Check className="w-3.5 h-3.5" />
                Listo
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
