import React, { useState } from 'react';
import { Plus, Info, Camera, X } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function AutorreportePage() {
  const {
    currentRole,
    currentUser,
    autorreportes,
    addAutorreporte,
    reportModalOpen,
    setReportModalOpen,
    showToast,
  } = useApp();

  const [statusFilter, setStatusFilter] = useState('all');
  const [categoryType, setCategoryType] = useState('riesgos');
  const [tipoRiesgo, setTipoRiesgo] = useState('Condición Insegura');
  const [localizacion, setLocalizacion] = useState('');
  const [cie10, setCie10] = useState('');
  const [dias, setDias] = useState('3');
  const [fileName, setFileName] = useState('');

  let visibleReports = autorreportes;
  if (currentRole === 'employee') {
    visibleReports = visibleReports.filter(
      (r) => r.trabajador === currentUser.fullName || r.trabajador === 'María Gómez'
    );
  }
  if (statusFilter !== 'all') {
    visibleReports = visibleReports.filter((r) =>
      r.estado.toLowerCase().includes(statusFilter.toLowerCase())
    );
  }

  const handleSubmit = (e) => {
    e.preventDefault();
    const newId = `AR-${100 + autorreportes.length + 1}`;
    const now = new Date();
    const formattedDate = `${now.getDate().toString().padStart(2, '0')}/${(now.getMonth() + 1)
      .toString()
      .padStart(2, '0')}/${now.getFullYear()} ${now.getHours()}:${now
      .getMinutes()
      .toString()
      .padStart(2, '0')}`;

    addAutorreporte({
      id: newId,
      trabajador: currentUser.fullName,
      categoria: categoryType === 'riesgos' ? tipoRiesgo : `Incapacidad Médica (${dias || 1} días)`,
      localizacion: categoryType === 'riesgos' ? localizacion : `Domicilio / EPS (CIE-10: ${cie10 || 'N/A'})`,
      fecha: formattedDate,
      estado: 'Abierto',
      tipo: categoryType,
    });

    setReportModalOpen(false);
    setLocalizacion('');
    setCie10('');
    setFileName('');
  };

  return (
    <section className="space-y-6" data-purpose="view-autorreporte" id="view-autorreporte">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Autorreporte de Condiciones de Trabajo y Salud
          </h2>
          <p className="text-xs text-slate-500">
            Mecanismo participativo legal (Decreto 1072 de 2015)
          </p>
        </div>

        {/* p09: Prominent Red Button for Autorreporte */}
        <button
          type="button"
          onClick={() => setReportModalOpen(true)}
          className="px-4 py-2.5 bg-rose-700 hover:bg-rose-800 text-white font-bold text-xs rounded-xl shadow-md flex items-center gap-2 transition-all"
        >
          <Plus className="w-4 h-4" />
          <span>Generar Autorreporte</span>
        </button>
      </div>

      {/* Explanatory States Box */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs p-4">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-2 flex items-center gap-2">
          <Info className="w-4 h-4 text-brand-700" />
          Guía de Estados del Reporte
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 text-xs">
          <div className="p-2.5 rounded-lg bg-blue-50 border border-blue-200">
            <span className="badge-status bg-blue-100 text-blue-800 mb-1">Abierto / Radicado</span>
            <p className="text-[11px] text-blue-900 mt-1">Reporte nuevo recién ingresado.</p>
          </div>
          <div className="p-2.5 rounded-lg bg-amber-50 border border-amber-200">
            <span className="badge-status bg-amber-100 text-amber-800 mb-1">En revisión</span>
            <p className="text-[11px] text-amber-900 mt-1">El área SST inspecciona el caso.</p>
          </div>
          <div className="p-2.5 rounded-lg bg-purple-50 border border-purple-200">
            <span className="badge-status bg-purple-100 text-purple-800 mb-1">En plan de acción</span>
            <p className="text-[11px] text-purple-900 mt-1">Se ejecutan medidas correctivas.</p>
          </div>
          <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200">
            <span className="badge-status bg-emerald-100 text-emerald-800 mb-1">Cerrado / Resuelto</span>
            <p className="text-[11px] text-emerald-900 mt-1">Riesgo controlado o gestionado.</p>
          </div>
          <div className="p-2.5 rounded-lg bg-rose-50 border border-rose-200">
            <span className="badge-status bg-rose-100 text-rose-800 mb-1">Aprobado / Rechazado</span>
            <p className="text-[11px] text-rose-900 mt-1">Exclusivo incapacidades.</p>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-slate-900">
            {currentRole === 'employee'
              ? 'Lista de Autorreportes DEL EMPLEADO (Historial)'
              : 'Lista de Autorreportes de TODOS los Empleados'}
          </h3>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="text-xs rounded-lg border-slate-300 py-1.5"
          >
            <option value="all">Todos los estados</option>
            <option value="abierto">Abierto</option>
            <option value="revisión">En revisión</option>
            <option value="aprobado">Aprobado</option>
            <option value="cerrado">Cerrado</option>
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] uppercase font-bold text-slate-600">
                <th className="p-3">Radicado</th>
                <th className="p-3">Trabajador</th>
                <th className="p-3">Categoría</th>
                <th className="p-3">Localización</th>
                <th className="p-3">Fecha</th>
                <th className="p-3">Estado</th>
                <th className="p-3 text-right">Acción</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {visibleReports.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center p-6 text-slate-500">
                    No se encontraron reportes con los filtros seleccionados.
                  </td>
                </tr>
              ) : (
                visibleReports.map((r) => {
                  let badgeColor = 'bg-blue-100 text-blue-900 font-bold';
                  if (r.estado === 'En revisión') badgeColor = 'bg-amber-100 text-amber-900 font-bold';
                  if (r.estado === 'Cerrado' || r.estado === 'Aprobado')
                    badgeColor = 'bg-emerald-100 text-emerald-900 font-bold';
                  if (r.estado === 'Rechazado') badgeColor = 'bg-rose-100 text-rose-900 font-bold';

                  return (
                    <tr key={r.id} className="hover:bg-slate-50">
                      <td className="p-3 font-mono font-bold text-slate-900">{r.id}</td>
                      <td className="p-3 font-semibold text-slate-900">{r.trabajador}</td>
                      <td className="p-3 text-slate-700">{r.categoria}</td>
                      <td className="p-3 text-slate-600">{r.localizacion}</td>
                      <td className="p-3 text-slate-600">{r.fecha}</td>
                      <td className="p-3">
                        <span className={`badge-status ${badgeColor}`}>{r.estado}</span>
                      </td>
                      <td className="p-3 text-right">
                        <button
                          type="button"
                          onClick={() =>
                            showToast(
                              `Caso ${r.id}: ${r.trabajador} • ${r.localizacion} (${r.estado})`
                            )
                          }
                          className="text-xs text-brand-800 hover:text-brand-950 font-bold"
                        >
                          Ver Ficha
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal Generar Autorreporte */}
      {reportModalOpen && (
        <div
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="bg-white rounded-2xl max-w-xl w-full shadow-2xl border border-slate-200 overflow-hidden max-h-[92vh] flex flex-col">
            <div className="p-5 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">Radicar Nuevo Autorreporte SG-SST</h3>
              <button
                type="button"
                onClick={() => setReportModalOpen(false)}
                className="p-1.5 rounded-full hover:bg-slate-200 text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="p-5 space-y-4 text-xs overflow-y-auto">
              <div className="grid grid-cols-2 gap-3">
                <label className={`p-3 rounded-xl border cursor-pointer flex items-center gap-2 ${categoryType === 'riesgos' ? 'border-rose-700 bg-rose-50 font-bold' : 'border-slate-200'}`}>
                  <input
                    type="radio"
                    name="cat"
                    checked={categoryType === 'riesgos'}
                    onChange={() => setCategoryType('riesgos')}
                    className="text-rose-700"
                  />
                  <span>Riesgos y Accidentes</span>
                </label>
                <label className={`p-3 rounded-xl border cursor-pointer flex items-center gap-2 ${categoryType === 'incapacidades' ? 'border-rose-700 bg-rose-50 font-bold' : 'border-slate-200'}`}>
                  <input
                    type="radio"
                    name="cat"
                    checked={categoryType === 'incapacidades'}
                    onChange={() => setCategoryType('incapacidades')}
                    className="text-rose-700"
                  />
                  <span>Incapacidades Médicas</span>
                </label>
              </div>

              {categoryType === 'riesgos' ? (
                <div className="space-y-3">
                  <div>
                    <label className="block font-bold mb-1">Tipo de Novedad</label>
                    <select
                      value={tipoRiesgo}
                      onChange={(e) => setTipoRiesgo(e.target.value)}
                      className="w-full rounded-lg border-slate-300 text-xs"
                    >
                      <option>Condición Insegura</option>
                      <option>Acto Inseguro</option>
                      <option>Incidente de Trabajo</option>
                      <option>Peligro Biomecánico / Ergonómico</option>
                    </select>
                  </div>
                  <div>
                    <label className="block font-bold mb-1">Localización Exacta *</label>
                    <input
                      type="text"
                      required
                      value={localizacion}
                      onChange={(e) => setLocalizacion(e.target.value)}
                      placeholder="Ej: Planta 2, Línea de envasado, Pasillo 4"
                      className="w-full rounded-lg border-slate-300 text-xs"
                    />
                  </div>
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block font-bold mb-1">Código CIE-10</label>
                    <input
                      type="text"
                      value={cie10}
                      onChange={(e) => setCie10(e.target.value)}
                      placeholder="Ej: J00, M54.5"
                      className="w-full rounded-lg border-slate-300 text-xs"
                    />
                  </div>
                  <div>
                    <label className="block font-bold mb-1">Días Otorgados *</label>
                    <input
                      type="number"
                      min="1"
                      max="180"
                      required
                      value={dias}
                      onChange={(e) => setDias(e.target.value)}
                      className="w-full rounded-lg border-slate-300 text-xs"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="block font-bold mb-1">Trabajador Reportante</label>
                <input
                  type="text"
                  readOnly
                  value={`${currentUser.fullName} (C.C. ${currentUser.cedula})`}
                  className="w-full rounded-lg bg-slate-100 border-slate-300 text-slate-600 text-xs"
                />
              </div>

              <div>
                <label className="block font-bold mb-1">Evidencia Fotográfica o Soporte PDF</label>
                <label className="block border border-dashed border-slate-300 rounded-lg p-3 text-center hover:bg-slate-50 cursor-pointer">
                  <Camera className="w-5 h-5 mx-auto text-slate-400 mb-1" />
                  <span className="text-xs text-brand-700 font-semibold">
                    {fileName ? `Adjuntado: ${fileName}` : 'Haga clic para adjuntar foto o certificado'}
                  </span>
                  <input
                    type="file"
                    className="hidden"
                    onChange={(e) => {
                      if (e.target.files?.[0]) setFileName(e.target.files[0].name);
                    }}
                  />
                </label>
              </div>

              <div className="pt-3 border-t border-slate-200 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setReportModalOpen(false)}
                  className="px-4 py-2 border border-slate-300 rounded-lg font-semibold text-slate-700"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 bg-rose-700 hover:bg-rose-800 text-white font-bold rounded-lg shadow-sm"
                >
                  Radicar Reporte
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
