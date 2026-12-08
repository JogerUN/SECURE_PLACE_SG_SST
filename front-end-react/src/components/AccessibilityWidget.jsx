import React, { useState, useEffect, useRef, useCallback } from 'react';
import { createPortal } from 'react-dom';
import {
  X,
  RotateCcw,
  Contrast,
  Focus,
  EyeOff,
  Sparkles,
  Volume2,
  Type,
} from 'lucide-react';

const STORAGE_KEY = 'secureplace_a11y_prefs';

const DEFAULT_PREFS = {
  contrast: 'normal', // 'normal' | 'dark' | 'light'
  grayscale: false,
  focusVisible: false,
  reduceMotion: false,
  screenReader: false,
  fontScale: 100,
};

function loadPrefs() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_PREFS;
    return { ...DEFAULT_PREFS, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_PREFS;
  }
}

/**
 * Ensures interactive elements and images expose accessible names for assistive technologies.
 */
function syncAriaAttributes() {
  document.querySelectorAll('img:not([alt])').forEach((img) => {
    const label = img.getAttribute('aria-label') || img.getAttribute('title') || '';
    img.setAttribute('alt', label);
  });

  document.querySelectorAll('button, a[href], input, select, textarea').forEach((el) => {
    const hasName =
      el.getAttribute('aria-label') ||
      el.getAttribute('aria-labelledby') ||
      (el.textContent && el.textContent.trim().length > 0);
    if (!hasName) {
      const fallback =
        el.getAttribute('title') ||
        el.getAttribute('placeholder') ||
        el.getAttribute('name');
      if (fallback) {
        el.setAttribute('aria-label', fallback);
      }
    }
  });
}

export default function AccessibilityWidget({ expanded = true }) {
  const [open, setOpen] = useState(false);
  const [prefs, setPrefs] = useState(loadPrefs);
  const [announcement, setAnnouncement] = useState('');
  const [focusedAriaInfo, setFocusedAriaInfo] = useState('');
  const triggerRef = useRef(null);
  const panelRef = useRef(null);

  const announce = useCallback((msg) => {
    setAnnouncement('');
    requestAnimationFrame(() => setAnnouncement(msg));
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle('a11y-contrast-dark', prefs.contrast === 'dark');
    root.classList.toggle('a11y-contrast-light', prefs.contrast === 'light');
    root.classList.toggle('a11y-grayscale', prefs.grayscale);
    root.classList.toggle('a11y-focus-visible', prefs.focusVisible);
    root.classList.toggle('a11y-reduce-motion', prefs.reduceMotion);
    root.classList.toggle('a11y-screen-reader', prefs.screenReader);
    root.style.fontSize = `${prefs.fontScale}%`;

    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch {
      // Ignore storage quota errors
    }
  }, [prefs]);

  // Screen reader / ARIA compatibility mode: audit DOM & announce focused elements
  useEffect(() => {
    if (!prefs.screenReader) {
      setFocusedAriaInfo('');
      return undefined;
    }

    syncAriaAttributes();

    const handleFocusIn = (e) => {
      const target = e.target;
      if (!target || target === document.body) return;
      const role = target.getAttribute('role') || target.tagName.toLowerCase();
      const label =
        target.getAttribute('aria-label') ||
        target.getAttribute('alt') ||
        target.getAttribute('title') ||
        target.textContent?.trim().slice(0, 60) ||
        'Elemento sin etiqueta';
      setFocusedAriaInfo(`[${role}] ${label}`);
    };

    document.addEventListener('focusin', handleFocusIn);
    return () => document.removeEventListener('focusin', handleFocusIn);
  }, [prefs.screenReader]);

  // Close on Escape and restore focus to trigger button
  useEffect(() => {
    if (!open) return undefined;

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open]);

  const updatePref = (key, value, message) => {
    setPrefs((prev) => ({ ...prev, [key]: value }));
    if (message) announce(message);
  };

  const decreaseFont = () => {
    const next = Math.max(80, prefs.fontScale - 10);
    updatePref('fontScale', next, `Tamaño de texto ajustado al ${next}%`);
  };

  const increaseFont = () => {
    const next = Math.min(150, prefs.fontScale + 10);
    updatePref('fontScale', next, `Tamaño de texto ajustado al ${next}%`);
  };

  const resetAll = () => {
    setPrefs(DEFAULT_PREFS);
    announce('Opciones de accesibilidad restablecidas a valores predeterminados');
  };

  const toggleOptions = [
    {
      key: 'focusVisible',
      label: 'Resaltado de foco (Tab)',
      description: 'Borde visible al navegar con teclado',
      icon: Focus,
      val: prefs.focusVisible,
    },
    {
      key: 'screenReader',
      label: 'Lector de pantalla (ARIA)',
      description: 'Etiquetas ARIA y anuncios en vivo',
      icon: Volume2,
      val: prefs.screenReader,
    },
    {
      key: 'grayscale',
      label: 'Escala de grises / Monocromo',
      description: 'Reduce la saturación de color',
      icon: EyeOff,
      val: prefs.grayscale,
    },
    {
      key: 'reduceMotion',
      label: 'Reducción de movimiento',
      description: 'Desactiva animaciones y transiciones',
      icon: Sparkles,
      val: prefs.reduceMotion,
    },
  ];

  const panelPositionClass = expanded ? 'lg:left-[16.75rem]' : 'lg:left-[5.75rem]';

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        id="sidebar-a11y-btn"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-haspopup="dialog"
        aria-controls="a11y-panel"
        aria-label="Opciones de accesibilidad WCAG 2.2 y NTC 5854"
        title="Accesibilidad (WCAG 2.2 AA / NTC 5854)"
        className={`a11y-trigger-btn w-full flex items-center ${
          expanded ? 'justify-start gap-3 px-3 py-2.5' : 'justify-center px-2 py-2.5'
        } rounded-xl bg-brand-700 hover:bg-brand-800 text-white font-bold text-xs shadow-sm transition-colors cursor-pointer`}
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          className="w-5 h-5 flex-shrink-0 text-white"
          fill="currentColor"
          aria-hidden="true"
        >
          <path d="M10.59,5.41Q10,4.82 10,4q0-0.83 0.59-1.41T12,2t1.41,0.59T14,4q0,0.82-0.59,1.41T12,6T10.59,5.41ZM9,22V9H3V7H21V9H15V22H13V16H11v6H9Z" />
        </svg>
        {expanded && <span className="truncate">Accesibilidad</span>}
      </button>

      {open &&
        createPortal(
          <div
            ref={panelRef}
            id="a11y-panel"
            role="dialog"
            aria-modal="false"
            aria-labelledby="a11y-panel-title"
            className={`fixed bottom-4 left-4 ${panelPositionClass} z-50 w-80 max-w-[calc(100vw-2rem)] max-h-[85vh] overflow-y-auto bg-white rounded-2xl border border-slate-300 shadow-2xl p-4 text-xs space-y-3.5`}
          >
            <div className="flex items-center justify-between border-b border-slate-200 pb-2.5">
              <div>
                <h2 id="a11y-panel-title" className="font-bold text-slate-900 text-sm">
                  Accesibilidad
                </h2>
                <p className="text-[11px] text-slate-500">WCAG 2.2 Nivel AA · NTC 5854</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  triggerRef.current?.focus();
                }}
                aria-label="Cerrar panel de accesibilidad"
                className="p-1.5 rounded-full hover:bg-slate-100 text-slate-600"
              >
                <X className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>

            {/* 1. Ajuste de tamaño de texto (A+ / A-) */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="font-bold text-slate-700 flex items-center gap-1.5">
                  <Type className="w-3.5 h-3.5 text-brand-700" aria-hidden="true" />
                  Tamaño de texto
                </span>
                <span className="font-bold text-brand-700">{prefs.fontScale}%</span>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={decreaseFont}
                  disabled={prefs.fontScale <= 80}
                  aria-label="Disminuir tamaño de texto"
                  className="flex-1 py-1.5 rounded-lg border border-slate-300 font-bold hover:bg-slate-100 disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  A-
                </button>
                <button
                  type="button"
                  onClick={increaseFont}
                  disabled={prefs.fontScale >= 150}
                  aria-label="Aumentar tamaño de texto"
                  className="flex-1 py-1.5 rounded-lg border border-slate-300 font-bold hover:bg-slate-100 disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  A+
                </button>
              </div>
            </div>

            {/* 2. Modo de alto contraste / Tema oscuro */}
            <div>
              <span className="font-bold text-slate-700 mb-1.5 flex items-center gap-1.5">
                <Contrast className="w-3.5 h-3.5 text-brand-700" aria-hidden="true" />
                Alto contraste / Tema
              </span>
              <div className="grid grid-cols-3 gap-1.5" role="group" aria-label="Modo de contraste">
                {[
                  { id: 'normal', label: 'Normal' },
                  { id: 'dark', label: 'Oscuro' },
                  { id: 'light', label: 'Claro' },
                ].map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    aria-pressed={prefs.contrast === m.id}
                    onClick={() =>
                      updatePref('contrast', m.id, `Modo de contraste cambiado a ${m.label}`)
                    }
                    className={`py-1.5 rounded-lg font-bold border transition-colors ${
                      prefs.contrast === m.id
                        ? 'bg-brand-700 text-white border-brand-700'
                        : 'border-slate-300 text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>
            </div>

            {/* 3, 4, 5, 6: Foco teclado, ARIA, Escala de grises, Reducción de movimiento */}
            <div className="space-y-2 pt-1 border-t border-slate-100">
              {toggleOptions.map((opt) => {
                const Icon = opt.icon;
                return (
                  <div key={opt.key} className="flex items-center justify-between gap-2 py-1">
                    <div className="flex items-start gap-2 min-w-0">
                      <Icon className="w-4 h-4 text-brand-700 mt-0.5 flex-shrink-0" aria-hidden="true" />
                      <div className="min-w-0">
                        <span id={`a11y-lbl-${opt.key}`} className="block font-semibold text-slate-800">
                          {opt.label}
                        </span>
                        <span className="block text-[11px] text-slate-500 leading-tight">
                          {opt.description}
                        </span>
                      </div>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={opt.val}
                      aria-labelledby={`a11y-lbl-${opt.key}`}
                      onClick={() =>
                        updatePref(
                          opt.key,
                          !opt.val,
                          `${opt.label} ${!opt.val ? 'activado' : 'desactivado'}`
                        )
                      }
                      className={`relative inline-flex h-5 w-9 flex-shrink-0 items-center rounded-full transition-colors cursor-pointer ${
                        opt.val ? 'bg-brand-700' : 'bg-slate-300'
                      }`}
                    >
                      <span
                        className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white transition-transform ${
                          opt.val ? 'translate-x-4' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </div>
                );
              })}
            </div>

            {prefs.screenReader && (
              <div
                aria-live="polite"
                className="rounded-lg bg-slate-100 border border-slate-200 px-2.5 py-2 text-[11px] text-slate-700"
              >
                <span className="font-bold block text-slate-900">Lector ARIA activo:</span>
                <span>{focusedAriaInfo || 'Navegue con Tab para inspeccionar etiquetas ARIA'}</span>
              </div>
            )}

            <div className="sr-only" role="status" aria-live="polite">
              {announcement}
            </div>

            <button
              type="button"
              onClick={resetAll}
              className="w-full py-2 rounded-lg border border-slate-300 text-slate-700 font-bold hover:bg-slate-100 flex items-center justify-center gap-1.5"
            >
              <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
              Restablecer configuración
            </button>
          </div>,
          document.body
        )}
    </>
  );
}
