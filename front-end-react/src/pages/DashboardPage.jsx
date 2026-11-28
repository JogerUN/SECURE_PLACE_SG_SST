import React, { useState } from 'react';
import {
  Users,
  FileText,
  BookOpen,
  AlertTriangle,
  Calendar as CalendarIcon,
  ChevronLeft,
  ChevronRight,
  Plus,
  CheckSquare,
  Square,
  Clock,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { dashboardService } from '../services/api';

const MONTH_NAMES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
];

export default function DashboardPage() {
  const {
    currentRole,
    currentUser,
    employees,
    capacitaciones,
    autorreportes,
    calendarEvents,
    tasks,
    toggleTaskStatus,
    eventConfirmations,
    saveEventConfirmation,
    navigateToView,
    setReportModalOpen,
  } = useApp();

  const [month, setMonth] = useState(4); // 4 = Mayo
  const [year, setYear] = useState(2025);
  const [filter, setFilter] = useState('all');
  const [selectedEvent, setSelectedEvent] = useState(null);

  // p04: Mandatory confirmation form state
  const [confNombre, setConfNombre] = useState('');
  const [confApellido, setConfApellido] = useState('');
  const [confCedula, setConfCedula] = useState('');
  const [confAsistencia, setConfAsistencia] = useState('si');
  const [confMotivo, setConfMotivo] = useState('Incapacidad');
  const [confOtroDetalle, setConfOtroDetalle] = useState('');

  const kpis = dashboardService.computeKPIs({ employees, capacitaciones, autorreportes });

  const changeMonth = (offset) => {
    let m = month + offset;
    let y = year;
    if (m > 11) { m = 0; y++; }
    if (m < 0) { m = 11; y--; }
    setMonth(m);
    setYear(y);
  };

  const openEventModal = (evt) => {
    setSelectedEvent(evt);
    setConfNombre(currentUser.nombres || currentUser.fullName.split(' ')[0] || '');
    setConfApellido(currentUser.apellidos || currentUser.fullName.split(' ')[1] || '');
    setConfCedula(currentUser.cedula || '');
    const existing = eventConfirmations[evt.id];
    if (existing) {
      setConfAsistencia(existing.asistencia);
      setConfMotivo(existing.motivo || 'Incapacidad');
      setConfOtroDetalle(existing.otroDetalle || '');
    } else {
      setConfAsistencia('si');
      setConfMotivo('Incapacidad');
      setConfOtroDetalle('');
    }
  };

  const handleConfirmSubmit = async (e) => {
    e.preventDefault();
    if (!selectedEvent) return;
    const payload = {
      eventId: selectedEvent.id,
      nombre: confNombre.trim(),
      apellido: confApellido.trim(),
      cedula: confCedula.trim(),
      asistencia: confAsistencia,
      motivo: confAsistencia === 'no' ? confMotivo : null,
      otroDetalle: confAsistencia === 'no' && confMotivo === 'Otro' ? confOtroDetalle.trim() : '',
    };
    await dashboardService.submitEventConfirmation(payload);
    saveEventConfirmation(selectedEvent.id, payload);
    setSelectedEvent(null);
  };

  // Calendar grid computation
  const firstDayOfMonth = new Date(year, month, 1).getDay();
  const offsetDays = (firstDayOfMonth + 6) % 7;
  const totalDays = new Date(year, month + 1, 0).getDate();

  const pendingTasks = tasks.filter((t) => t.estado === 'pendiente');
  const completedTasks = tasks.filter((t) => t.estado === 'completada');

  return (
    <section className="space-y-6" data-purpose="view-dashboard" id="view-dashboard">
      {/* KPI Cards (Admin & COPASST) */}
      {currentRole !== 'employee' ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" id="dashboard-kpis-admin">
          <div className="bg-white rounded-xl p-4 border border-slate-200 shadow-xs flex items-center justify-between hover:border-brand-500 transition-colors">
            <div>
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wide">Total Empleados</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{kpis.totalEmpleados}</h3>
              <span className="text-xs text-emerald-700 font-semibold">{kpis.subEmpleados}</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-teal-100/70 text-brand-800 flex items-center justify-center">
              <Users className="w-5 h-5" />
            </div>
          </div>

          <div className="bg-white rounded-xl p-4 border border-slate-200 shadow-xs flex items-center justify-between hover:border-brand-500 transition-colors">
            <div>
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wide">Actas Vigentes</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{kpis.actasVigentes}</h3>
              <span className="text-xs text-slate-600 font-semibold">{kpis.subActas}</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-blue-100 text-blue-800 flex items-center justify-center">
              <FileText className="w-5 h-5" />
            </div>
          </div>

          <div className="bg-white rounded-xl p-4 border border-slate-200 shadow-xs flex items-center justify-between hover:border-brand-500 transition-colors">
            <div>
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wide">Capacitaciones Mes</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{kpis.capacitacionesMes}</h3>
              <span className="text-xs text-amber-700 font-semibold">{kpis.subCapacitaciones}</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-amber-100 text-amber-800 flex items-center justify-center">
              <BookOpen className="w-5 h-5" />
            </div>
          </div>

          <div className="bg-white rounded-xl p-4 border border-slate-200 shadow-xs flex items-center justify-between hover:border-brand-500 transition-colors">
            <div>
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wide">Casos Autorreporte</p>
              <h3 className="text-2xl font-extrabold text-rose-700 mt-1">{kpis.casosAbiertos}</h3>
              <span className="text-xs text-rose-700 font-semibold">{kpis.subCasos}</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-rose-100 text-rose-800 flex items-center justify-center">
              <AlertTriangle className="w-5 h-5" />
            </div>
          </div>
        </div>
      ) : (
        /* Employee Welcome Banner */
        <div
          id="dashboard-kpis-employee"
          className="bg-gradient-to-r from-brand-700 to-teal-800 text-white rounded-xl p-5 shadow-sm"
        >
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div>
              <span className="inline-block px-2.5 py-1 bg-white/20 backdrop-blur rounded text-xs font-semibold mb-2">
                Portal del Empleado
              </span>
              <h2 className="text-xl font-bold">Espacio de Seguridad &amp; Autocuidado</h2>
              <p className="text-sm text-teal-100 max-w-2xl mt-1">
                Aquí puedes consultar tus eventos programados, confirmar asistencia y reportar incidentes o radicar incapacidades.
              </p>
            </div>
            {/* p09: Red Autorreporte button */}
            <button
              type="button"
              onClick={() => {
                navigateToView('autorreporte');
                setReportModalOpen(true);
              }}
              className="px-4 py-2.5 bg-rose-700 hover:bg-rose-800 text-white font-bold text-xs rounded-lg shadow-md transition-colors flex items-center gap-2 border border-rose-500/40"
            >
              <Plus className="w-4 h-4" />
              Generar Autorreporte
            </button>
          </div>
        </div>
      )}

      {/* Main Layout: Calendar (Left 8 cols) + Pending Tasks from Actas (Right 4 cols - p08) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Calendar Section */}
        <div className="xl:col-span-8 bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="p-4 sm:p-5 border-b border-slate-200 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-teal-50 text-brand-700 flex items-center justify-center">
                <CalendarIcon className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Calendario de Eventos SST</h2>
                <p className="text-xs text-slate-500">
                  Haz clic en un evento para ver detalles y confirmar asistencia
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <div className="flex items-center bg-slate-100 rounded-lg p-1 text-xs">
                {[
                  { id: 'all', label: 'Todos' },
                  { id: 'copasst', label: 'COPASST' },
                  { id: 'capacitacion', label: 'Capacitaciones' },
                ].map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    onClick={() => setFilter(f.id)}
                    className={`px-2.5 py-1 rounded-lg font-semibold transition-colors ${
                      filter === f.id
                        ? 'bg-white font-bold text-slate-900 shadow-xs ring-1 ring-slate-200'
                        : 'text-slate-700 hover:text-slate-950'
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-1 bg-white border border-slate-200 rounded-lg p-0.5">
                <button
                  type="button"
                  aria-label="Mes anterior"
                  onClick={() => changeMonth(-1)}
                  className="p-1.5 text-slate-700 hover:bg-slate-100 rounded"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span className="text-xs font-bold px-2 text-slate-800">
                  {MONTH_NAMES[month]} {year}
                </span>
                <button
                  type="button"
                  aria-label="Mes siguiente"
                  onClick={() => changeMonth(1)}
                  className="p-1.5 text-slate-700 hover:bg-slate-100 rounded"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>

          <div className="p-4 overflow-x-auto">
            <div className="min-w-[640px]">
              <div className="grid grid-cols-7 gap-px mb-2 text-center text-xs font-bold uppercase tracking-wider text-slate-500">
                {['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'].map((d) => (
                  <div key={d} className="py-2">{d}</div>
                ))}
              </div>

              <div className="grid grid-cols-7 gap-2">
                {Array.from({ length: offsetDays }).map((_, i) => (
                  <div key={`empty-${i}`} className="h-28 rounded-xl bg-slate-50/50 border border-slate-100 p-2 opacity-40" />
                ))}

                {Array.from({ length: totalDays }).map((_, idx) => {
                  const day = idx + 1;
                  const evt = calendarEvents.find(
                    (e) => e.day === day && e.month === month + 1 && (filter === 'all' || filter === e.type)
                  );
                  const isToday = day === 14 && month === 4 && year === 2025;

                  let badgeColor = 'bg-brand-700 text-white';
                  if (evt?.type === 'capacitacion') badgeColor = 'bg-amber-600 text-white';
                  if (evt?.type === 'inspeccion') badgeColor = 'bg-purple-700 text-white';

                  return (
                    <div
                      key={day}
                      className={`h-28 rounded-xl border p-2 flex flex-col justify-between hover:shadow-xs transition-shadow ${
                        isToday ? 'border-brand-700 bg-teal-50/40 ring-2 ring-brand-700' : 'border-slate-200 bg-white'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span
                          className={`text-xs font-bold ${
                            isToday
                              ? 'text-brand-900 bg-brand-100 w-5 h-5 rounded-full flex items-center justify-center'
                              : 'text-slate-700'
                          }`}
                        >
                          {day}
                        </span>
                        {isToday && <span className="text-[9px] font-bold text-brand-800 uppercase">Hoy</span>}
                      </div>

                      {evt && (
                        <button
                          type="button"
                          onClick={() => openEventModal(evt)}
                          title={`${evt.title}${evt.horaInicio ? ` (${evt.horaInicio} - ${evt.horaFin})` : ''}`}
                          className={`mt-1 p-1.5 rounded-lg ${badgeColor} text-left w-full hover:opacity-95 shadow-xs transition-opacity`}
                        >
                          <div className="text-[10px] font-bold truncate">{evt.title}</div>
                          {/* p03: Show start/end times for COPASST & Capacitaciones; NOT for extintores */}
                          {evt.horaInicio && evt.horaFin && (
                            <div className="text-[9px] opacity-90 flex items-center gap-0.5 mt-0.5 font-semibold">
                              <Clock className="w-2.5 h-2.5 flex-shrink-0" />
                              <span className="truncate">{evt.horaInicio} - {evt.horaFin}</span>
                            </div>
                          )}
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* p08: Zona de Tareas Pendientes (Diferenciada de Eventos) */}
        <div className="xl:col-span-4 bg-white rounded-xl border border-slate-200 shadow-xs p-5 flex flex-col">
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-200">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Compromisos &amp; Tareas de Actas</h3>
              <p className="text-[11px] text-slate-500">
                Generadas automáticamente al crear o editar actas
              </p>
            </div>
            <span className="badge-status bg-amber-100 text-amber-900 font-bold text-[10px]">
              {pendingTasks.length} Por hacer
            </span>
          </div>

          <div className="space-y-4 flex-1 overflow-y-auto max-h-[500px] pr-1">
            {/* Por hacer */}
            <div>
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-rose-800 mb-2">
                Pendientes por hacer ({pendingTasks.length})
              </h4>
              {pendingTasks.length === 0 ? (
                <p className="text-xs text-slate-500 italic p-2 bg-slate-50 rounded-lg">
                  ¡Todas las tareas pactadas en actas están completadas!
                </p>
              ) : (
                <div className="space-y-2">
                  {pendingTasks.map((t) => (
                    <div
                      key={t.id}
                      onClick={() => toggleTaskStatus(t.id)}
                      role="button"
                      tabIndex={0}
                      className="p-2.5 rounded-xl border border-amber-200 bg-amber-50/40 hover:bg-amber-50 cursor-pointer transition-colors flex items-start gap-2.5"
                    >
                      <Square className="w-4 h-4 text-amber-700 flex-shrink-0 mt-0.5" />
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-bold text-slate-900 leading-snug">{t.title}</p>
                        <p className="text-[10px] text-slate-600 mt-1">
                          Acta #{t.actaNumber} • {t.responsable} • Plazo: {t.plazo}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Ya hechas */}
            <div className="pt-2 border-t border-slate-100">
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-emerald-800 mb-2">
                Completadas ({completedTasks.length})
              </h4>
              <div className="space-y-2">
                {completedTasks.map((t) => (
                  <div
                    key={t.id}
                    onClick={() => toggleTaskStatus(t.id)}
                    role="button"
                    tabIndex={0}
                    className="p-2.5 rounded-xl border border-emerald-200 bg-emerald-50/40 hover:bg-emerald-50 cursor-pointer transition-colors flex items-start gap-2.5"
                  >
                    <CheckSquare className="w-4 h-4 text-emerald-700 flex-shrink-0 mt-0.5" />
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-semibold text-slate-600 line-through leading-snug">
                        {t.title}
                      </p>
                      <p className="text-[10px] text-slate-500 mt-0.5">
                        Acta #{t.actaNumber} • {t.responsable}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* p04: Event Detail & Mandatory Attendance Confirmation Modal */}
      {selectedEvent && (
        <div
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-event-title"
        >
          <div className="bg-white rounded-2xl max-w-md w-full p-6 border border-slate-200 shadow-2xl relative max-h-[90vh] overflow-y-auto">
            <button
              type="button"
              onClick={() => setSelectedEvent(null)}
              aria-label="Cerrar ventana de evento"
              className="absolute top-4 right-4 p-1.5 rounded-full bg-slate-100 hover:bg-rose-100 text-slate-600 hover:text-rose-800 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>

            <span className="badge-status bg-brand-100 text-brand-900 text-[10px] font-bold mb-2">
              {selectedEvent.label}
            </span>
            <h3 id="modal-event-title" className="text-base font-bold text-slate-900 pr-8">
              {selectedEvent.title}
            </h3>
            <p className="text-xs text-slate-600 mt-1">
              Fecha: {selectedEvent.day} de {MONTH_NAMES[month]} de {year}
              {selectedEvent.horaInicio && selectedEvent.horaFin && (
                <span className="block font-bold text-brand-800 mt-1">
                  Horario: {selectedEvent.horaInicio} — {selectedEvent.horaFin}
                </span>
              )}
            </p>
            <p className="text-xs text-slate-700 bg-slate-50 p-3 rounded-xl border border-slate-200 mt-3">
              {selectedEvent.descripcion}
            </p>

            {selectedEvent.confirmacionObligatoria ? (
              <form onSubmit={handleConfirmSubmit} className="mt-4 pt-4 border-t border-slate-200 space-y-3 text-xs">
                <div className="flex items-center justify-between">
                  <h4 className="font-bold text-slate-900 uppercase text-[11px]">
                    Confirmación Obligatoria de Asistencia
                  </h4>
                  {eventConfirmations[selectedEvent.id] && (
                    <span className="badge-status bg-emerald-100 text-emerald-900 text-[10px]">
                      Registrado
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Nombre *</label>
                    <input
                      type="text"
                      required
                      value={confNombre}
                      onChange={(e) => setConfNombre(e.target.value)}
                      className="w-full rounded-lg border-slate-300 text-xs py-1.5 px-2.5"
                    />
                  </div>
                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Apellido *</label>
                    <input
                      type="text"
                      required
                      value={confApellido}
                      onChange={(e) => setConfApellido(e.target.value)}
                      className="w-full rounded-lg border-slate-300 text-xs py-1.5 px-2.5"
                    />
                  </div>
                </div>

                <div>
                  <label className="block font-bold text-slate-700 mb-1">Cédula de Ciudadanía *</label>
                  <input
                    type="text"
                    required
                    value={confCedula}
                    onChange={(e) => setConfCedula(e.target.value)}
                    className="w-full rounded-lg border-slate-300 text-xs py-1.5 px-2.5"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-700 mb-1">¿Confirmas tu asistencia? *</label>
                  <div className="grid grid-cols-2 gap-2">
                    <label className={`flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer ${confAsistencia === 'si' ? 'border-brand-700 bg-brand-50 font-bold' : 'border-slate-200'}`}>
                      <input
                        type="radio"
                        name="asistencia"
                        value="si"
                        checked={confAsistencia === 'si'}
                        onChange={() => setConfAsistencia('si')}
                        className="text-brand-700"
                      />
                      <span>Sí, asistiré</span>
                    </label>
                    <label className={`flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer ${confAsistencia === 'no' ? 'border-rose-700 bg-rose-50 font-bold' : 'border-slate-200'}`}>
                      <input
                        type="radio"
                        name="asistencia"
                        value="no"
                        checked={confAsistencia === 'no'}
                        onChange={() => setConfAsistencia('no')}
                        className="text-rose-700"
                      />
                      <span>No asistiré</span>
                    </label>
                  </div>
                </div>

                {confAsistencia === 'no' && (
                  <div className="space-y-2 p-3 rounded-xl bg-rose-50/70 border border-rose-200">
                    <label className="block font-bold text-rose-900">Motivo de Inasistencia *</label>
                    <select
                      value={confMotivo}
                      onChange={(e) => setConfMotivo(e.target.value)}
                      className="w-full rounded-lg border-rose-300 text-xs py-1.5 px-2.5 bg-white"
                    >
                      <option value="Incapacidad">Incapacidad médica</option>
                      <option value="Vacaciones">Vacaciones</option>
                      <option value="Viaje">Viaje laboral / personal</option>
                      <option value="Otro">Otro motivo</option>
                    </select>
                    {confMotivo === 'Otro' && (
                      <input
                        type="text"
                        required
                        value={confOtroDetalle}
                        onChange={(e) => setConfOtroDetalle(e.target.value)}
                        placeholder="Especifique el motivo..."
                        className="w-full rounded-lg border-rose-300 text-xs py-1.5 px-2.5 bg-white"
                      />
                    )}
                  </div>
                )}

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setSelectedEvent(null)}
                    className="px-4 py-2 border border-slate-300 rounded-xl text-slate-700 font-semibold hover:bg-slate-50"
                  >
                    Cerrar
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 bg-brand-700 text-white rounded-xl font-bold hover:bg-brand-800"
                  >
                    Enviar Confirmación
                  </button>
                </div>
              </form>
            ) : (
              <div className="mt-4 pt-3 border-t border-slate-200 flex items-center justify-between">
                <span className="text-[11px] text-slate-500">Evento informativo (no requiere confirmación)</span>
                <button
                  type="button"
                  onClick={() => setSelectedEvent(null)}
                  className="px-4 py-2 bg-slate-900 text-white text-xs font-bold rounded-xl hover:bg-slate-800"
                >
                  Cerrar
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
