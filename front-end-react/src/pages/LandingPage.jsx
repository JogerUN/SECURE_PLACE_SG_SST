import React, { useEffect, useState } from 'react';
import { Home, Plus, ShieldCheck, FileText, Zap, Users, BookOpen, ClipboardCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function LandingPage() {
  const { currentUser, currentRole, navigateToView, setReportModalOpen } = useApp();
  const [typedText, setTypedText] = useState('');

  useEffect(() => {
    const fullText = `Excelente día ${currentUser.fullName}, ¿listo para empezar? Juntos construimos un entorno seguro y saludable.`;
    let idx = 0;
    setTypedText('');
    const interval = setInterval(() => {
      if (idx <= fullText.length) {
        setTypedText(fullText.slice(0, idx));
        idx++;
      } else {
        clearInterval(interval);
      }
    }, 32);
    return () => clearInterval(interval);
  }, [currentUser.fullName]);

  return (
    <section className="space-y-6" data-purpose="view-landing" id="view-landing">
      {/* Hero Banner */}
      <div className="relative overflow-hidden rounded-3xl border border-slate-200/80 bg-white shadow-sm p-6 sm:p-10 lg:p-12 min-h-[440px] flex flex-col justify-between">
        <div className="absolute inset-0 bg-subtle-watermark opacity-[0.045] pointer-events-none mix-blend-multiply" />
        <div className="absolute -right-20 -bottom-20 w-96 h-96 bg-brand-50 rounded-full blur-3xl pointer-events-none opacity-60" />

        <div className="relative z-10 flex flex-wrap items-center justify-between gap-3">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-brand-50 border border-brand-200 text-brand-800 text-xs font-bold shadow-xs">
            <span className="w-2 h-2 rounded-full bg-brand-600 animate-pulse" />
            <span>Plataforma Oficial SG-SST • República de Colombia</span>
          </div>
          <div className="text-xs text-slate-500 font-medium">
            Decreto 1072 de 2015 &amp; Resolución 0312 de 2019
          </div>
        </div>

        <div className="relative z-10 my-8 max-w-4xl">
          <p className="text-xs sm:text-sm font-bold uppercase tracking-wider text-brand-800 mb-2">
            Bienvenido a SecurePlace
          </p>
          <h2 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold text-slate-900 leading-tight min-h-[4rem] sm:min-h-[5rem] flex items-center">
            <span>
              {typedText}
              <span className="typewriter-caret" aria-hidden="true" />
            </span>
          </h2>
          <p className="text-sm sm:text-base text-slate-600 max-w-2xl mt-3 leading-relaxed">
            Espacio digital unificado para la gestión integral de la seguridad, salud ocupacional, registro de comités COPASST y autorreportes en tiempo real. Tu bienestar y prevención son nuestra máxima prioridad.
          </p>

          <div className="flex flex-wrap items-center gap-3 mt-6">
            <button
              type="button"
              onClick={() => navigateToView('dashboard')}
              className="px-5 py-2.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold shadow-sm transition-all flex items-center gap-2"
            >
              <Home className="w-4 h-4" />
              Ir al Panel de control
            </button>

            {/* p09: Prominent Red Button for Autorreporte */}
            <button
              type="button"
              onClick={() => {
                navigateToView('autorreporte');
                setReportModalOpen(true);
              }}
              className="px-5 py-2.5 rounded-xl bg-rose-700 hover:bg-rose-800 text-white text-xs font-bold shadow-sm transition-all flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              Generar Autorreporte
            </button>

            <button
              type="button"
              onClick={() => navigateToView('perfil')}
              className="px-4 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-800 text-xs font-semibold transition-all"
            >
              Ver mi Perfil de Empleado &rarr;
            </button>
          </div>
        </div>

        <div className="relative z-10 grid grid-cols-1 sm:grid-cols-3 gap-4 pt-6 border-t border-slate-100">
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-teal-50 text-brand-800 flex items-center justify-center flex-shrink-0 mt-0.5">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900">Prevención Activa</h4>
              <p className="text-xs sm:text-sm text-slate-600 leading-snug mt-0.5">
                Monitoreo continuo de peligros físicos, ergonómicos y psicosociales.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-800 flex items-center justify-center flex-shrink-0 mt-0.5">
              <FileText className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900">COPASST Certificado</h4>
              <p className="text-xs sm:text-sm text-slate-600 leading-snug mt-0.5">
                Actas oficiales conforme al Formato FT-SST-014 con hash SHA-256.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-800 flex items-center justify-center flex-shrink-0 mt-0.5">
              <Zap className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900">Respuesta Inmediata</h4>
              <p className="text-xs sm:text-sm text-slate-600 leading-snug mt-0.5">
                Notificación automática ante accidentes de trabajo o incapacidades EPS.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* 3 Material 3 Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="m3-surface p-6 flex flex-col justify-between">
          <div>
            <div className="w-10 h-10 rounded-xl bg-teal-50 text-brand-800 flex items-center justify-center mb-4">
              <Users className="w-5 h-5" />
            </div>
            <h3 className="text-base font-bold text-slate-900 mb-1.5">Directorio de Empleados</h3>
            <p className="text-sm text-slate-600 leading-relaxed">
              Base de datos de trabajadores con afiliación ARL, exámenes médicos periódicos, recomendaciones de aptitud y batería psicosocial.
            </p>
          </div>
          <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs sm:text-sm font-bold text-emerald-800">148 Afiliados Activos</span>
            <button
              type="button"
              onClick={() => navigateToView(currentRole === 'admin' ? 'empleados' : 'perfil')}
              className="text-xs sm:text-sm font-bold text-brand-800 hover:text-brand-950"
            >
              Explorar &rarr;
            </button>
          </div>
        </div>

        <div className="m3-surface p-6 flex flex-col justify-between">
          <div>
            <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-800 flex items-center justify-center mb-4">
              <BookOpen className="w-5 h-5" />
            </div>
            <h3 className="text-base font-bold text-slate-900 mb-1.5">Capacitaciones &amp; Brigadas</h3>
            <p className="text-sm text-slate-600 leading-relaxed">
              Programación de charlas obligatorias, trabajo seguro en alturas, prevención contra fuego y brigada de primeros auxilios.
            </p>
          </div>
          <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs sm:text-sm font-bold text-amber-800">4 Sesiones este Mes</span>
            <button
              type="button"
              onClick={() => navigateToView(currentRole === 'admin' ? 'capacitaciones' : 'dashboard')}
              className="text-xs sm:text-sm font-bold text-brand-800 hover:text-brand-950"
            >
              Ver Cronograma &rarr;
            </button>
          </div>
        </div>

        <div className="m3-surface p-6 flex flex-col justify-between">
          <div>
            <div className="w-10 h-10 rounded-xl bg-rose-50 text-rose-800 flex items-center justify-center mb-4">
              <ClipboardCheck className="w-5 h-5" />
            </div>
            <h3 className="text-base font-bold text-slate-900 mb-1.5">Autorreporte de Condiciones</h3>
            <p className="text-sm text-slate-600 leading-relaxed">
              Canal directo para radicar condiciones o actos inseguros e incapacidades médicas con trazabilidad legal y soporte documental.
            </p>
          </div>
          <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs sm:text-sm font-bold text-rose-800">Canal Confidencial Activo</span>
            <button
              type="button"
              onClick={() => navigateToView('autorreporte')}
              className="text-xs sm:text-sm font-bold text-brand-800 hover:text-brand-950"
            >
              Consultar &rarr;
            </button>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="mt-8 pt-8 pb-4 border-t border-slate-200/80 text-xs text-slate-600">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <div className="w-6 h-6 rounded bg-brand-700 text-white font-bold text-xs flex items-center justify-center">
                SP
              </div>
              <span className="font-bold text-slate-900 text-sm">SecurePlace SG-SST</span>
            </div>
            <p className="text-xs sm:text-sm text-slate-500 leading-relaxed">
              Plataforma tecnológica para la administración del Sistema de Gestión de Seguridad y Salud en el Trabajo de empresas en Colombia.
            </p>
          </div>

          <div>
            <h4 className="font-bold text-slate-800 uppercase tracking-wider text-xs mb-2">
              Marco Normativo Legal
            </h4>
            <ul className="space-y-1 text-xs sm:text-sm text-slate-600">
              <li>• Decreto Único Reglamentario 1072 de 2015</li>
              <li>• Resolución 0312 de 2019 (Estándares Mínimos)</li>
              <li>• Circular 071 de 2020 MinTrabajo (Firmas Digitales)</li>
              <li>• Resolución 2404 de 2019 (Riesgo Psicosocial)</li>
            </ul>
          </div>

          <div>
            <h4 className="font-bold text-slate-800 uppercase tracking-wider text-xs mb-2">
              Líneas de Atención &amp; Emergencia
            </h4>
            <div className="space-y-1 text-xs sm:text-sm text-slate-600">
              <p><strong>ARL SURA:</strong> 01 8000 511 414 / #888</p>
              <p><strong>Línea SST Interna:</strong> Ext. 104 - 105</p>
              <p><strong>Correo SST:</strong> sst@empresa.com</p>
              <p><strong>Emergencias Nacionales:</strong> 123</p>
            </div>
          </div>

          <div>
            <h4 className="font-bold text-slate-800 uppercase tracking-wider text-xs mb-2">
              Seguridad &amp; Privacidad
            </h4>
            <div className="space-y-1 text-xs sm:text-sm text-slate-600">
              <p>• Datos protegidos bajo Ley 1581 de 2012 (Habeas Data).</p>
              <p>• Cifrado de documentos y actas con SHA-256.</p>
              <p>• Acceso basado en roles RBAC.</p>
            </div>
          </div>
        </div>

        <div className="border-t border-slate-200/60 pt-4 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500">
          <span>© 2025-2026 SecurePlace SG-SST. Desarrollado con Material Design 3 &amp; React.</span>
          <div className="flex items-center gap-4">
            <span>Versión 2.5.0</span>
            <span>•</span>
            <span className="text-brand-800 font-bold">Conforme Estándares Mínimos 0312</span>
          </div>
        </div>
      </footer>
    </section>
  );
}
