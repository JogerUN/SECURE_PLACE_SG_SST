import React, { useState } from 'react';
import { Eye, Pencil, X } from 'lucide-react';
import { useApp } from '../context/AppContext';

export default function EmpleadosPage() {
  const {
    employees,
    selectedEmployeeId,
    setSelectedEmployeeId,
    setPdfPreviewEmployee,
    updateEmployee,
  } = useApp();

  const [searchTerm, setSearchTerm] = useState('');
  const [editingEmp, setEditingEmp] = useState(null);

  const filtered = employees.filter((e) => {
    const t = searchTerm.toLowerCase().trim();
    return (
      e.name.toLowerCase().includes(t) ||
      e.cc.includes(t) ||
      e.cargo.toLowerCase().includes(t) ||
      e.area.toLowerCase().includes(t)
    );
  });

  const activeEmp = employees.find((e) => e.id === selectedEmployeeId) || employees[0];

  const handleSaveEdit = (e) => {
    e.preventDefault();
    updateEmployee(editingEmp);
    setEditingEmp(null);
  };

  return (
    <section className="space-y-6" data-purpose="view-empleados" id="view-empleados">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Directorio de Empleados</h2>
          <p className="text-xs text-slate-500">Gestión sociodemográfica, salud ocupacional y afiliaciones</p>
        </div>
        <div className="flex items-center gap-3">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Buscar por nombre, cédula o cargo..."
            className="text-xs rounded-lg border-slate-300 focus:border-brand-700 focus:ring-brand-700 w-full sm:w-64"
          />
          <span className="px-3 py-1.5 bg-brand-50 text-brand-800 font-bold text-xs rounded-lg border border-brand-200 flex-shrink-0">
            148 Activos
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left List */}
        <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden flex flex-col max-h-[680px]">
          <div className="p-3.5 border-b border-slate-200 bg-slate-50 flex justify-between items-center">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-600">Lista del Personal</span>
            <span className="text-[11px] text-slate-500">Selecciona para ver ficha</span>
          </div>
          <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
            {filtered.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500">
                No se encontraron empleados coincidentes.
              </div>
            ) : (
              filtered.map((emp) => {
                const isSelected = emp.id === activeEmp?.id;
                const initials = emp.name.split(' ').map((n) => n[0]).slice(0, 2).join('');
                return (
                  <button
                    key={emp.id}
                    type="button"
                    onClick={() => setSelectedEmployeeId(emp.id)}
                    className={`w-full text-left p-3.5 hover:bg-slate-100/70 flex items-center justify-between transition-colors ${
                      isSelected ? 'bg-teal-50/60 border-l-4 border-brand-700' : ''
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-xl bg-slate-200 text-slate-800 font-bold text-xs flex items-center justify-center">
                        {initials}
                      </div>
                      <div>
                        <p className="text-xs font-bold text-slate-900">{emp.name}</p>
                        <p className="text-[11px] text-slate-600 font-medium">
                          {emp.cargo} • {emp.area}
                        </p>
                      </div>
                    </div>
                    <span className="badge-status bg-emerald-100 text-emerald-900 text-[10px] font-bold">
                      {emp.estado}
                    </span>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Detail Panel */}
        {activeEmp && (
          <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200 shadow-xs p-6 flex flex-col justify-between">
            <div>
              <div className="flex items-start justify-between border-b border-slate-100 pb-4 mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-14 h-14 rounded-xl bg-teal-100 text-teal-900 font-bold text-lg flex items-center justify-center border border-teal-200">
                    {activeEmp.name.split(' ').map((n) => n[0]).slice(0, 2).join('')}
                  </div>
                  <div>
                    <h3 className="text-lg font-bold text-slate-900">{activeEmp.name}</h3>
                    <p className="text-xs text-slate-600">{activeEmp.cargo} • C.C. {activeEmp.cc}</p>
                    <span className="badge-status bg-emerald-100 text-emerald-900 mt-1">{activeEmp.estado}</span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-xs text-slate-400 block">Sede</span>
                  <span className="text-xs font-semibold text-slate-700">Planta Principal - Bogotá</span>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs text-slate-600">
                <div className="border border-slate-200 rounded-lg p-3.5 bg-slate-50/50">
                  <h4 className="font-bold uppercase text-brand-800 mb-2">Datos Básicos / Sociodemográfico</h4>
                  <p><strong className="text-slate-800">Edad / Género:</strong> {activeEmp.edad} años / {activeEmp.genero}</p>
                  <p><strong className="text-slate-800">Escolaridad:</strong> {activeEmp.escolaridad}</p>
                  <p><strong className="text-slate-800">Estado Civil:</strong> {activeEmp.estratoCivil}</p>
                  <p><strong className="text-slate-800">Emergencia:</strong> {activeEmp.emergencia}</p>
                </div>

                <div className="border border-slate-200 rounded-lg p-3.5 bg-slate-50/50">
                  <h4 className="font-bold uppercase text-brand-800 mb-2">Datos Salud Ocupacional</h4>
                  <p><strong className="text-slate-800">Examen Periódico:</strong> {activeEmp.examenPeriodico}</p>
                  <p><strong className="text-slate-800">Aptitud:</strong> {activeEmp.conceptoAptitud}</p>
                  <p><strong className="text-slate-800">Recomendaciones:</strong> {activeEmp.recomendaciones}</p>
                  <p><strong className="text-slate-800">Alergias:</strong> {activeEmp.alergias}</p>
                </div>

                <div className="border border-slate-200 rounded-lg p-3.5 bg-slate-50/50">
                  <h4 className="font-bold uppercase text-brand-800 mb-2">Contrato / Modalidad</h4>
                  <p><strong className="text-slate-800">Tipo:</strong> {activeEmp.tipoContrato}</p>
                  <p><strong className="text-slate-800">Modalidad:</strong> {activeEmp.modalidad}</p>
                  <p><strong className="text-slate-800">Ingreso:</strong> {activeEmp.fechaIngreso}</p>
                </div>

                <div className="border border-slate-200 rounded-lg p-3.5 bg-slate-50/50">
                  <h4 className="font-bold uppercase text-brand-800 mb-2">Afiliación ARL</h4>
                  <p><strong className="text-slate-800">Entidad:</strong> {activeEmp.arl}</p>
                  <p><strong className="text-slate-800">Riesgo:</strong> {activeEmp.claseRiesgo}</p>
                  <p><strong className="text-slate-800">EPS:</strong> {activeEmp.eps}</p>
                </div>
              </div>
            </div>

            <div className="pt-4 mt-4 border-t border-slate-200 flex flex-wrap justify-end gap-3">
              {/* p05: "Ver ficha PDF" with Eye icon (read-only, cannot download) */}
              <button
                type="button"
                onClick={() => setPdfPreviewEmployee(activeEmp)}
                className="px-3.5 py-1.5 rounded-lg border border-slate-300 text-xs font-bold text-slate-800 hover:bg-slate-100 flex items-center gap-1.5 transition-colors"
              >
                <Eye className="w-4 h-4 text-brand-700" />
                Ver ficha PDF
              </button>
              <button
                type="button"
                onClick={() => setEditingEmp({ ...activeEmp })}
                className="px-3.5 py-1.5 rounded-lg bg-brand-700 text-white text-xs font-bold hover:bg-brand-800 flex items-center gap-1.5 transition-colors"
              >
                <Pencil className="w-3.5 h-3.5" />
                Editar Datos de SST
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Edit Employee Modal */}
      {editingEmp && (
        <div
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 border border-slate-200 shadow-2xl relative max-h-[90vh] overflow-y-auto">
            <button
              type="button"
              onClick={() => setEditingEmp(null)}
              className="absolute top-4 right-4 text-slate-500 hover:text-slate-800 p-1.5 rounded-lg"
            >
              <X className="w-5 h-5" />
            </button>
            <h3 className="text-base font-bold text-slate-900 mb-4">Editar Ficha SG-SST de Empleado</h3>
            <form onSubmit={handleSaveEdit} className="space-y-3 text-xs">
              <div>
                <label className="block font-bold text-slate-700 mb-1">Nombre Completo</label>
                <input
                  type="text"
                  required
                  value={editingEmp.name}
                  onChange={(e) => setEditingEmp({ ...editingEmp, name: e.target.value })}
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Cargo Laboral</label>
                  <input
                    type="text"
                    required
                    value={editingEmp.cargo}
                    onChange={(e) => setEditingEmp({ ...editingEmp, cargo: e.target.value })}
                    className="w-full rounded-lg border-slate-300 text-xs"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Área</label>
                  <input
                    type="text"
                    required
                    value={editingEmp.area}
                    onChange={(e) => setEditingEmp({ ...editingEmp, area: e.target.value })}
                    className="w-full rounded-lg border-slate-300 text-xs"
                  />
                </div>
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Alergias / Antecedentes</label>
                <input
                  type="text"
                  value={editingEmp.alergias}
                  onChange={(e) => setEditingEmp({ ...editingEmp, alergias: e.target.value })}
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditingEmp(null)}
                  className="px-4 py-2 border border-slate-300 rounded-lg text-slate-700 font-semibold"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 bg-brand-700 text-white rounded-lg font-bold hover:bg-brand-800"
                >
                  Guardar Cambios
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
