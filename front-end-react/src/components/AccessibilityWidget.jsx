import React, { useState, useEffect } from 'react';
import { X, RotateCcw } from 'lucide-react';

export default function AccessibilityWidget() {
  const [open, setOpen] = useState(false);
  const [contrast, setContrast] = useState('normal'); // 'normal' | 'dark' | 'light'
  const [grayscale, setGrayscale] = useState(false);
  const [dyslexic, setDyslexic] = useState(false);
  const [focusVisible, setFocusVisible] = useState(false);
  const [reduceMotion, setReduceMotion] = useState(false);
  const [fontScale, setFontScale] = useState(100);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle('a11y-contrast-dark', contrast === 'dark');
    root.classList.toggle('a11y-contrast-light', contrast === 'light');
    root.classList.toggle('a11y-grayscale', grayscale);
    root.classList.toggle('a11y-dyslexic-font', dyslexic);
    root.classList.toggle('a11y-focus-visible', focusVisible);
    root.classList.toggle('a11y-reduce-motion', reduceMotion);
    root.style.fontSize = `${fontScale}%`;
  }, [contrast, grayscale, dyslexic, focusVisible, reduceMotion, fontScale]);

  const resetAll = () => {
    setContrast('normal');
    setGrayscale(false);
    setDyslexic(false);
    setFocusVisible(false);
    setReduceMotion(false);
    setFontScale(100);
  };

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {open && (
        <div
          role="dialog"
          aria-label="Opciones de Accesibilidad WCAG 2.2"
          className="mb-3 w-72 bg-white rounded-2xl border border-slate-300 shadow-2xl p-4 text-xs space-y-3"
        >
          <div className="flex items-center justify-between border-b border-slate-200 pb-2">
            <span className="font-bold text-slate-900">Accesibilidad (WCAG 2.2 AA)</span>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Cerrar panel de accesibilidad"
              className="p-1 rounded-full hover:bg-slate-100 text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div>
            <span className="block font-bold text-slate-700 mb-1.5">Tamaño de texto ({fontScale}%)</span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setFontScale((s) => Math.max(85, s - 10))}
                className="flex-1 py-1.5 rounded-lg border border-slate-300 font-bold hover:bg-slate-100"
              >
                A-
              </button>
              <button
                type="button"
                onClick={() => setFontScale((s) => Math.min(130, s + 10))}
                className="flex-1 py-1.5 rounded-lg border border-slate-300 font-bold hover:bg-slate-100"
              >
                A+
              </button>
            </div>
          </div>

          <div>
            <span className="block font-bold text-slate-700 mb-1.5">Modo de Contraste</span>
            <div className="grid grid-cols-3 gap-1.5">
              {[
                { id: 'normal', label: 'Normal' },
                { id: 'dark', label: 'Oscuro' },
                { id: 'light', label: 'Claro' },
              ].map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setContrast(m.id)}
                  className={`py-1.5 rounded-lg font-bold border ${
                    contrast === m.id
                      ? 'bg-brand-700 text-white border-brand-700'
                      : 'border-slate-300 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-1.5 pt-1">
            {[
              { label: 'Escala de grises', val: grayscale, set: setGrayscale },
              { label: 'Fuente lectura fácil', val: dyslexic, set: setDyslexic },
              { label: 'Resaltar foco teclado', val: focusVisible, set: setFocusVisible },
              { label: 'Reducir animaciones', val: reduceMotion, set: setReduceMotion },
            ].map((opt) => (
              <label key={opt.label} className="flex items-center justify-between cursor-pointer py-1">
                <span className="font-semibold text-slate-700">{opt.label}</span>
                <input
                  type="checkbox"
                  checked={opt.val}
                  onChange={(e) => opt.set(e.target.checked)}
                  className="rounded border-slate-300 text-brand-700 focus:ring-brand-700"
                />
              </label>
            ))}
          </div>

          <button
            type="button"
            onClick={resetAll}
            className="w-full py-1.5 rounded-lg border border-slate-300 text-slate-700 font-bold hover:bg-slate-100 flex items-center justify-center gap-1.5"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Restablecer
          </button>
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label="Abrir opciones de accesibilidad"
        className="w-12 h-12 rounded-full bg-brand-700 hover:bg-brand-800 text-white shadow-xl flex items-center justify-center border-2 border-white transition-transform hover:scale-105"
      >
        <img src="/logo_accesibilidad.svg" alt="Accesibilidad" className="w-6 h-6 invert" />
      </button>
    </div>
  );
}
