import React, { useState } from 'react';
import { Plus, Clock, MapPin, Calendar, X } from 'lucide-react';
import { useApp } from '../context/AppContext';
import TimePickerControl from '../components/TimePickerControl';

export default function ReunionesPage() {
  const { reuniones, addReunion, showToast } = useApp();
  const [modalOpen, setModalOpen] = useState(false);

  const [tipo, setTipo] = useState('Ordinaria Mensual');
  const [titulo, setTitulo] = useState('');
  const [fecha, setFecha] = useState('2025-05-25');
  const [horaInicio, setHoraInicio] = useState('09:00 AM');
  const [horaFin, setHoraFin] = useState('11:00 AM');
  const [lugar, setLugar] = useState('');
  const [orden, setOrden] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    const parts = fecha.split('-');
    const formattedDate = parts.length === 3 ? `${parts[2]}/${parts[1]}/${parts[0]}` : fecha;
    addReunion({
      id: `REU-${Date.now().toString().slice(-3)}`,
      tipo,
      titulo: titulo.trim() || `${tipo} COPASST`,
      fecha: formattedDate,
      horaInicio,
      horaFin,
      lugar: lugar.trim(),
      orden: orden.trim(),
      estado: 'Programada',
      confirmacionObligatoria: true,
    });
    setModalOpen(false);
    setTitulo('');
    setLugar('');
    setOrden('');
  };

  return (
    <section className="space-y-6" data-purpose="view-reuniones" id="view-reuniones">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Comité Paritario de SST (COPASST)</h2>
          <p className="text-xs text-slate-500">Convocatoria, horarios y seguimiento de acuerdos periódicos</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="px-3.5 py-2 bg-brand-700 text-white font-bold text-xs rounded-lg hover:bg-brand-800 flex items-center gap-1.5 shadow-xs transition-colors"
          >
            <Plus className="w-4 h-4" />
            Agendar reunión
          </button>
          <button
            type="button"
            onClick={() => showToast('Seleccione una reunión programada para reprogramar fecha u horario.', 'warning')}
            className="px-3.5 py-2 bg-white border border-slate-300 text-slate-700 font-semibold text-xs rounded-lg hover:bg-slate-50"
          >
            Aplazar reunión
          </button>
          <button
            type="button"
            onClick={() => showToast('Para anular una convocatoria se requiere justificación legal del Presidente.', 'warning')}
            className="px-3.5 py-2 bg-rose-700 text-white font-bold text-xs rounded-lg hover:bg-rose-800 transition-colors"
          >
            Anular convocatoria
          </button>
        </div>
      </div>

      {/* Meetings Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {reuniones.map((r) => (
          <div key={r.id} className="m3-surface p-5 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="badge-status bg-brand-100 text-brand-900 text-[10px] font-bold">
                  {r.tipo}
                </span>
                <span className="badge-status bg-emerald-100 text-emerald-900 text-[10px] font-bold">
                  {r.estado}
                </span>
              </div>
              <h3 className="text-sm font-bold text-slate-900">{r.titulo}</h3>

              {/* p03: Hora de inicio y hora final claramente visibles */}
              <div className="mt-3 space-y-1.5 text-xs text-slate-700">
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-brand-700 flex-shrink-0" />
                  <span><strong>Fecha:</strong> {r.fecha}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-brand-700 flex-shrink-0" />
                  <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-teal-50 text-brand-900 font-bold border border-teal-200">
                    {r.horaInicio} — {r.horaFin}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-slate-500 flex-shrink-0" />
                  <span>{r.lugar}</span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Modal Agendar Reunión */}
      {modalOpen && (
        <div
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="bg-white rounded-2xl max-w-md w-full p-6 border border-slate-200 shadow-2xl relative">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              aria-label="Cerrar modal"
              className="absolute top-4 right-4 p-1.5 rounded-full bg-slate-100 hover:bg-rose-100 text-slate-600 hover:text-rose-800"
            >
              <X className="w-4 h-4" />
            </button>
            <h3 className="text-sm font-bold text-slate-900 mb-4">Agendar Convocatoria COPASST</h3>
            <form onSubmit={handleSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-bold text-slate-700 mb-1">Tipo de Reunión</label>
                <select
                  value={tipo}
                  onChange={(e) => setTipo(e.target.value)}
                  className="w-full rounded-lg border-slate-300 text-xs"
                >
                  <option>Ordinaria Mensual</option>
                  <option>Extraordinaria (Investigación AT)</option>
                </select>
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Título de la Sesión</label>
                <input
                  type="text"
                  required
                  value={titulo}
                  onChange={(e) => setTitulo(e.target.value)}
                  placeholder="Ej: Reunión Ordinaria Junio"
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Fecha</label>
                <input
                  type="date"
                  required
                  value={fecha}
                  onChange={(e) => setFecha(e.target.value)}
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>

              {/* p03: Hora de inicio y Hora final */}
              <div className="grid grid-cols-2 gap-3">
                <TimePickerControl
                  id="reu-hora-ini"
                  label="Hora de Inicio *"
                  value={horaInicio}
                  onChange={setHoraInicio}
                />
                <TimePickerControl
                  id="reu-hora-fin"
                  label="Hora Final *"
                  value={horaFin}
                  onChange={setHoraFin}
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1">Lugar o Enlace Virtual</label>
                <input
                  type="text"
                  required
                  value={lugar}
                  onChange={(e) => setLugar(e.target.value)}
                  placeholder="Ej: Sala de juntas o link Teams"
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1">Orden del Día</label>
                <textarea
                  rows={2}
                  value={orden}
                  onChange={(e) => setOrden(e.target.value)}
                  placeholder="Temas a tratar..."
                  className="w-full rounded-lg border-slate-300 text-xs"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 border border-slate-300 rounded-lg text-slate-700 font-semibold"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 bg-brand-700 text-white rounded-lg font-bold hover:bg-brand-800"
                >
                  Guardar y Convocar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
