import React from 'react';
import { Eye, X, ShieldCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';

/**
 * p05: View-only PDF preview modal for Employee profile ("Ver ficha PDF")
 * Does NOT allow downloading to protect sensitive sociodemographic & health data.
 */
export default function EmployeePdfPreviewModal() {
  const { pdfPreviewEmployee, setPdfPreviewEmployee } = useApp();
  if (!pdfPreviewEmployee) return null;

  const emp = pdfPreviewEmployee;

  return (
    <div
      className="fixed inset-0 bg-slate-900/65 backdrop-blur-xs z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-pdf-preview-title"
    >
      <div className="bg-white rounded-2xl max-w-2xl w-full p-6 border border-slate-200 shadow-2xl max-h-[90vh] flex flex-col">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-brand-100 text-brand-800 flex items-center justify-center">
              <Eye className="w-5 h-5" />
            </div>
            <div>
              <h3 id="modal-pdf-preview-title" className="text-sm font-bold text-slate-900">
                Vista Previa — Ficha Técnica SG-SST (Solo Lectura)
              </h3>
              <p className="text-[11px] text-slate-500">
                Visualización protegida conforme a Ley 1581 de 2012 (Descarga deshabilitada)
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setPdfPreviewEmployee(null)}
            aria-label="Cerrar vista previa"
            className="p-1.5 rounded-full bg-slate-100 hover:bg-rose-100 text-slate-600 hover:text-rose-800 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Simulated PDF Paper Sheet */}
        <div className="my-4 p-6 bg-slate-50 border border-slate-300 rounded-xl overflow-y-auto space-y-4 text-xs select-none">
          <div className="border-b-2 border-slate-800 pb-3 flex items-center justify-between">
            <div>
              <p className="font-extrabold text-sm text-slate-900 uppercase">SecurePlace SG-SST</p>
              <p className="text-[11px] text-slate-600">Ficha Sociodemográfica y Ocupacional del Trabajador</p>
            </div>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-900 text-[10px] font-bold">
              <ShieldCheck className="w-3.5 h-3.5" />
              Solo Lectura
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-white p-4 rounded-lg border border-slate-200">
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Nombre Completo</span>
              <span className="font-bold text-slate-900">{emp.name || emp.fullName}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Cédula</span>
              <span className="font-bold text-slate-900">{emp.cc || emp.cedula}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Cargo / Área</span>
              <span className="font-semibold text-slate-800">{emp.cargo} {emp.area ? `• ${emp.area}` : ''}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Afiliación ARL</span>
              <span className="font-semibold text-slate-800">{emp.arl_info || `${emp.arl || 'Seguros SURA'} • ${emp.claseRiesgo || 'Clase IV'}`}</span>
            </div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-slate-200 space-y-2">
            <h4 className="font-bold text-brand-800 uppercase text-[11px]">Salud Ocupacional &amp; Alergias</h4>
            <p><strong>Examen Periódico:</strong> {emp.examenPeriodico || emp.datos_salud?.examenPeriodico || 'Vigente'}</p>
            <p><strong>Concepto de Aptitud:</strong> {emp.conceptoAptitud || emp.datos_salud?.conceptoAptitud || 'Apto sin restricciones'}</p>
            <p><strong>Recomendaciones:</strong> {emp.recomendaciones || emp.datos_salud?.recomendaciones}</p>
            <p><strong>Antecedentes y Alergias:</strong> {emp.alergias || emp.datos_salud?.alergias}</p>
          </div>
        </div>

        <div className="flex justify-end pt-3 border-t border-slate-200">
          <button
            type="button"
            onClick={() => setPdfPreviewEmployee(null)}
            className="px-5 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold hover:bg-slate-800"
          >
            Cerrar Vista Previa
          </button>
        </div>
      </div>
    </div>
  );
}
