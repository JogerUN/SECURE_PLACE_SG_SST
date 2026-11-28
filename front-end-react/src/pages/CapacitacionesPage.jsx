import React, { useState } from 'react';
import { Plus, Clock, Calendar, Users, X, Ban } from 'lucide-react';
import { useApp } from '../context/AppContext';
import TimePickerControl from '../components/TimePickerControl';

export default function CapacitacionesPage() {
  const { capacitaciones, addCapacitacion, cancelCapacitacion } = useApp();

  const [agendarOpen, setAgendarOpen] = useState(false);
  const [cancelModalOpen, setCancelModalOpen] = useState(false);

  const [tema, setTema] = useState('');
  const [fecha, setFecha] = useState('2025-05-24');
  const [horaInicio, setHoraInicio] = useState('08:00 AM');
  const [horaFin, setHoraFin] = useState('10:00 AM');
  const [facilitador, setFacilitador] = useState('');

  const handleSchedule = (e) => {
    e.preventDefault();
    const parts = fecha.split('-');
    const formattedDate = parts.length === 3 ? `${parts[2]}/${parts[1]}/${parts[0]}` : fecha;
    addCapacitacion({
      id: `CAP-${Date.now().toString().slice(-3)}`,
      title: tema.trim(),
      date: formattedDate,
      horaInicio,
      horaFin,
      facilitador: facilitador.trim(),
      status: 'Programada este mes',
      asistieron: 0,
      total: 25,
      confirmacionObligatoria: true,
    });
    setAgendarOpen(false);
    setTema('');
    setFacilitador('');
  };

  return (
    <section className="space-y-6" data-purpose="view-capacitaciones" id="view-capacitaciones">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Plan Institucional de Capacitaciones</h2>
          <p className="text-xs text-slate-500">
            Cronograma formativo en prevención y estándares de riesgos laborales
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setAgendarOpen(true)}
            className="px-3.5 py-2 bg-brand-700 text-white font-bold text-xs rounded-lg hover:bg-brand-800 flex items-center gap-1.5 shadow-xs transition-colors"
          >
            <Plus className="w-4 h-4" />
            Agendar capacitación
          </button>

          {/* p10: Botón "Cancelar capacitación" en rojo sólido de alto contraste */}
          <button
            type="button"
            onClick={() => setCancelModalOpen(true)}
            className="px-3.5 py-2 bg-rose-700 hover:bg-rose-800 text-white font-bold text-xs rounded-lg flex items-center gap-1.5 shadow-xs transition-colors"
          >
            <Ban className="w-4 h-4" />
            Cancelar capacitación
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Training Cards (8 cols) */}
        <div className="lg:col-span-8 space-y-4">
          {capacitaciones.map((cap) => {
            const isCanceled = cap.status === 'Cancelada';
            const isDone = cap.status === 'Completada';
            return (
              <div
                key={cap.id}
                className={`m3-surface p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                  isCanceled ? 'opacity-65 bg-slate-50' : ''
                }`}
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`badge-status text-[10px] font-bold ${
                        isCanceled
                          ? 'bg-rose-100 text-rose-900'
                          : isDone
                          ? 'bg-emerald-100 text-emerald-900'
                          : 'bg-amber-100 text-amber-900'
                      }`}
                    >
                      {cap.status}
                    </span>
                    <span className="text-[11px] font-mono text-slate-500">{cap.id}</span>
                  </div>

                  <h3 className={`text-sm font-bold text-slate-900 ${isCanceled ? 'line-through' : ''}`}>
                    {cap.title}
                  </h3>

                  {/* p03 & p04: High-visibility date & start/end time */}
                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-700">
                    <span className="inline-flex items-center gap-1.5 font-semibold">
                      <Calendar className="w-4 h-4 text-brand-700" />
                      {cap.date}
                    </span>
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-brand-50 text-brand-900 font-extrabold border border-brand-200">
                      <Clock className="w-4 h-4 text-brand-700" />
                      {cap.horaInicio} — {cap.horaFin}
                    </span>
                    <span className="inline-flex items-center gap-1 text-slate-600">
                      <Users className="w-4 h-4 text-slate-400" />
                      {cap.asistieron}/{cap.total} inscritos
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-500">Facilitador: {cap.facilitador}</p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right: Summary Schedule */}
        <div className="lg:col-span-4 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs p-5">
            <h4 className="text-xs font-bold text-slate-700 uppercase mb-3">
              Cronograma de Capacitaciones
            </h4>
            <div className="space-y-3">
              {capacitaciones.map((cap) => (
                <div
                  key={cap.id}
                  className="p-3 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold text-brand-800">{cap.date}</span>
                    <span className="text-[10px] font-bold text-slate-900 bg-white px-2 py-0.5 rounded border border-slate-200">
                      {cap.horaInicio} - {cap.horaFin}
                    </span>
                  </div>
                  <h5 className="text-xs font-bold text-slate-900">{cap.title}</h5>
                  <p className="text-[11px] text-slate-600">{cap.facilitador}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Modal Agendar Capacitación */}
      {agendarOpen && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 border border-slate-200 shadow-2xl relative">
            <button
              type="button"
              onClick={() => setAgendarOpen(false)}
              aria-label="Cerrar modal"
              className="absolute top-4 right-4 p-1.5 rounded-full bg-slate-100 hover:bg-rose-100 text-slate-600 hover:text-rose-800"
            >
              <X className="w-4 h-4" />
            </button>
            <h3 className="text-sm font-bold text-slate-900 mb-4">Agendar Sesión de Capacitación</h3>
            <form onSubmit={handleSchedule} className="space-y-3 text-xs">
              <div>
                <label className="block font-bold text-slate-700 mb-1">Tema Técnico *</label>
                <input
                  type="text"
                  required
                  value={tema}
                  onChange={(e) => setTema(e.target.value)}
                  placeholder="Ej: Manejo de Sustancias Químicas"
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Fecha *</label>
                <input
                  type="date"
                  required
                  value={fecha}
                  onChange={(e) => setFecha(e.target.value)}
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>

              {/* p03 & p04: Intuitive Time Picker with X to close */}
              <div className="grid grid-cols-2 gap-3">
                <TimePickerControl
                  id="cap-hora-ini"
                  label="Hora de Inicio *"
                  value={horaInicio}
                  onChange={setHoraInicio}
                />
                <TimePickerControl
                  id="cap-hora-fin"
                  label="Hora Final *"
                  value={horaFin}
                  onChange={setHoraFin}
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1">Encargado / Facilitador *</label>
                <input
                  type="text"
                  required
                  value={facilitador}
                  onChange={(e) => setFacilitador(e.target.value)}
                  placeholder="Ej: Especialista ARL / Asesor Externo"
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button type="button" onClick={() => setAgendarOpen(false)} className="px-4 py-2 border border-slate-300 rounded-lg font-semibold">
                  Cancelar
                </button>
                <button type="submit" className="px-5 py-2 bg-brand-700 text-white rounded-lg font-bold hover:bg-brand-800">
                  Publicar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal Cancelar Capacitación (p10) */}
      {cancelModalOpen && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 border border-slate-200 shadow-2xl relative">
            <button
              type="button"
              onClick={() => setCancelModalOpen(false)}
              aria-label="Cerrar"
              className="absolute top-4 right-4 p-1.5 rounded-full bg-slate-100 hover:bg-rose-100 text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
            <h3 className="text-sm font-bold text-rose-800 mb-2">Cancelar Sesión de Capacitación</h3>
            <p className="text-xs text-slate-600 mb-4">
              Seleccione la sesión programada que desea anular. Se notificará a los empleados inscritos.
            </p>
            <div className="space-y-2 max-h-60 overflow-y-auto">
              {capacitaciones
                .filter((c) => c.status !== 'Cancelada' && c.status !== 'Completada')
                .map((c) => (
                  <div key={c.id} className="p-3 rounded-xl border border-slate-200 flex items-center justify-between gap-2">
                    <div className="text-xs">
                      <p className="font-bold text-slate-900">{c.title}</p>
                      <p className="text-[11px] text-slate-500">{c.date} • {c.horaInicio} - {c.horaFin}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        cancelCapacitacion(c.id);
                        setCancelModalOpen(false);
                      }}
                      className="px-3 py-1.5 rounded-lg bg-rose-700 hover:bg-rose-800 text-white text-xs font-bold flex-shrink-0"
                    >
                      Anular
                    </button>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
