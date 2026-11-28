import React, { useState } from 'react';
import {
  Pencil,
  Download,
  FileDown,
  UploadCloud,
  Mic,
  MessageSquarePlus,
  ShieldAlert,
  X,
  Check,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { actasService } from '../services/api';

export default function ActasPage() {
  const {
    currentRole,
    actas,
    selectedActaId,
    setSelectedActaId,
    updateActa,
    addActaSuggestion,
    generateDraftActaFromAudio,
    showToast,
  } = useApp();

  const [searchTerm, setSearchTerm] = useState('');
  const [uploadedFileName, setUploadedFileName] = useState('');
  const [editingActa, setEditingActa] = useState(null);
  const [markApproved, setMarkApproved] = useState(false);

  // p03: Suggestion state for draft/in-progress actas
  const [suggestionOpen, setSuggestionOpen] = useState(false);
  const [suggestionText, setSuggestionText] = useState('');

  // p07: Only Administrador and Miembro del COPASST can view Actas
  if (currentRole === 'employee') {
    return (
      <section className="m3-surface p-8 text-center max-w-lg mx-auto my-12 space-y-3">
        <div className="w-12 h-12 rounded-2xl bg-rose-100 text-rose-800 flex items-center justify-center mx-auto">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <h2 className="text-lg font-bold text-slate-900">Acceso Restringido</h2>
        <p className="text-xs text-slate-600">
          Las actas del comité solo pueden ser consultadas por <strong>Miembros del COPASST</strong> y <strong>Administradores</strong>.
        </p>
      </section>
    );
  }

  const filtered = actas.filter((a) => {
    const t = searchTerm.toLowerCase().trim();
    return (
      a.number.includes(t) ||
      a.title.toLowerCase().includes(t) ||
      a.status.toLowerCase().includes(t) ||
      a.fecha.toLowerCase().includes(t)
    );
  });

  const activeActa = actas.find((a) => a.id === selectedActaId) || actas[0];
  const isAdmin = currentRole === 'admin';
  const canEdit = isAdmin && activeActa?.status !== 'Aprobada';
  const isDraftOrInProgress = activeActa?.status === 'Borrador' || activeActa?.status === 'En proceso';

  const handleSaveEdit = (e) => {
    e.preventDefault();
    if (!editingActa) return;
    const updated = { ...editingActa };
    if (markApproved) {
      updated.status = 'Aprobada';
      updated.subLabel = `Fecha: ${updated.fecha} • Aprobada y sellada digitalmente`;
      updated.firmas = updated.firmas.map((f) => ({
        ...f,
        estado: `[FIRMADO DIGITALMENTE - SHA256: ${Math.random().toString(16).substring(2, 10)}...]`,
      }));
    }
    updateActa(updated);
    setEditingActa(null);
    setMarkApproved(false);
  };

  const handleSubmitSuggestion = async (e) => {
    e.preventDefault();
    if (!suggestionText.trim() || !activeActa) return;
    await actasService.addSuggestion(activeActa.id, suggestionText.trim());
    addActaSuggestion(activeActa.id, suggestionText.trim());
    setSuggestionText('');
    setSuggestionOpen(false);
  };

  return (
    <section className="space-y-6" data-purpose="view-actas" id="view-actas">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Repositorio Oficial de Actas SST</h2>
          <p className="text-xs text-slate-500">
            Documentación oficial FT-SST-014, evidencia de comités y transcripciones
          </p>
        </div>
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Buscar actas por código o tema..."
          className="text-xs rounded-lg border-slate-300 focus:border-brand-700 focus:ring-brand-700 w-full sm:w-64"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Actas List (4 cols) */}
        <div className="lg:col-span-4 space-y-3">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xs p-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-3">
              Registro de Actas
            </h3>
            <div className="space-y-2.5">
              {filtered.map((acta) => {
                const isSelected = acta.id === activeActa?.id;
                let badgeColor = 'bg-emerald-100 text-emerald-900 font-bold';
                if (acta.status === 'En proceso') badgeColor = 'bg-amber-100 text-amber-900 font-bold';
                if (acta.status === 'Borrador') badgeColor = 'bg-purple-100 text-purple-900 font-bold';

                return (
                  <button
                    key={acta.id}
                    type="button"
                    onClick={() => setSelectedActaId(acta.id)}
                    className={`w-full text-left p-3 rounded-xl transition-all ${
                      isSelected
                        ? 'border-2 border-brand-700 bg-teal-50/40'
                        : 'border border-slate-200 hover:border-slate-300 bg-white'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-slate-900">{acta.listTitle}</span>
                      <span className={`badge-status ${badgeColor} text-[10px] flex-shrink-0`}>
                        {acta.status}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600 mt-1">{acta.subLabel}</p>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Center: Official Format Viewer (5 cols Admin, 8 cols COPASST) */}
        {activeActa && (
          <div
            id="acta-viewer-column"
            className={`${
              isAdmin ? 'lg:col-span-5' : 'lg:col-span-8'
            } bg-white rounded-xl border border-slate-200 shadow-xs p-5 flex flex-col justify-between`}
          >
            <div>
              <div className="border-b border-slate-200 pb-3 flex flex-wrap items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-700">
                    Visor FT-SST-014
                  </span>
                  <span
                    className={`badge-status text-[10px] font-bold ${
                      activeActa.status === 'Aprobada'
                        ? 'bg-emerald-100 text-emerald-900'
                        : activeActa.status === 'En proceso'
                        ? 'bg-amber-100 text-amber-900'
                        : 'bg-purple-100 text-purple-900'
                    }`}
                  >
                    {activeActa.status}
                  </span>
                </div>

                <div className="flex items-center gap-2 flex-wrap">
                  {canEdit && (
                    <button
                      type="button"
                      onClick={() => {
                        setEditingActa({ ...activeActa });
                        setMarkApproved(false);
                      }}
                      className="px-2.5 py-1 text-xs font-bold rounded-lg bg-amber-600 text-white hover:bg-amber-700 flex items-center gap-1 shadow-xs"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      Editar Acta
                    </button>
                  )}

                  {/* p03: Allow suggestions when Acta is Borrador / En proceso */}
                  {isDraftOrInProgress && (
                    <button
                      type="button"
                      onClick={() => setSuggestionOpen(true)}
                      className="px-2.5 py-1 text-xs font-bold rounded-lg bg-brand-700 text-white hover:bg-brand-800 flex items-center gap-1 shadow-xs"
                    >
                      <MessageSquarePlus className="w-3.5 h-3.5" />
                      Sugerir Corrección
                    </button>
                  )}
                </div>
              </div>

              {/* Official Format Document */}
              <div className="text-xs text-slate-800 bg-white rounded-lg border border-slate-300 max-h-[540px] overflow-y-auto shadow-inner">
                <table className="w-full border-collapse border-b border-slate-400 text-center text-[11px]">
                  <tbody>
                    <tr>
                      <td className="w-1/4 p-2 border-r border-slate-400 font-bold bg-slate-50 text-slate-900">
                        SECURE PLACE
                        <span className="block text-[9px] text-slate-600 font-medium">SISTEMA DE GESTIÓN SST</span>
                      </td>
                      <td className="w-2/4 p-2 border-r border-slate-400 font-bold text-slate-900 text-xs">
                        SISTEMA DE GESTIÓN DE LA SEGURIDAD Y SALUD EN EL TRABAJO
                        <span className="block text-[10px] text-slate-700 font-semibold uppercase">
                          Formato Acta de Reunión del COPASST
                        </span>
                      </td>
                      <td className="w-1/4 p-1.5 text-[10px] text-left bg-slate-50 text-slate-700">
                        <div><strong>FORMATO:</strong> {activeActa.formCode}</div>
                        <div><strong>VERSIÓN:</strong> {activeActa.version}</div>
                        <div><strong>EMISIÓN:</strong> 12/04/2021</div>
                      </td>
                    </tr>
                  </tbody>
                </table>

                <div className="p-3.5 space-y-3">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-900 text-center border-b border-slate-200 pb-2">
                    {activeActa.title}
                  </h4>

                  <table className="w-full border-collapse border border-slate-300 text-[11px]">
                    <tbody>
                      <tr className="border-b border-slate-300 bg-slate-50">
                        <td className="p-1.5 border-r border-slate-300 w-1/2">
                          <strong>Fecha:</strong> {activeActa.fecha}
                        </td>
                        <td className="p-1.5 w-1/2">
                          <strong>Lugar:</strong> {activeActa.lugar}
                        </td>
                      </tr>
                      <tr className="border-b border-slate-300">
                        <td className="p-1.5 border-r border-slate-300">
                          <strong>Hora inicial:</strong> {activeActa.horaIni}
                        </td>
                        <td className="p-1.5">
                          <strong>Hora final:</strong> {activeActa.horaFin}
                        </td>
                      </tr>
                      <tr className="bg-slate-50">
                        <td colSpan={2} className="p-1.5">
                          <strong>Acta N.º:</strong> {activeActa.number} | <strong>Quórum:</strong>{' '}
                          <span className="text-emerald-800 font-semibold">{activeActa.quorum}</span>
                        </td>
                      </tr>
                    </tbody>
                  </table>

                  <table className="w-full border-collapse border border-slate-300 text-[10px]">
                    <thead>
                      <tr className="bg-slate-100 text-slate-900 font-bold border-b border-slate-300 uppercase">
                        <th className="p-1.5 border-r border-slate-300 text-left w-2/5">Agenda</th>
                        <th className="p-1.5 border-r border-slate-300 text-left w-2/5">Asistentes</th>
                        <th className="p-1.5 text-left w-1/5">Cargos</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr className="align-top">
                        <td className="p-1.5 border-r border-slate-300 whitespace-pre-line">{activeActa.agenda}</td>
                        <td className="p-1.5 border-r border-slate-300 whitespace-pre-line">{activeActa.asistentes}</td>
                        <td className="p-1.5 whitespace-pre-line">{activeActa.cargos}</td>
                      </tr>
                    </tbody>
                  </table>

                  <div className="border border-slate-300 rounded p-2.5 bg-slate-50/50 space-y-2 text-[11px]">
                    <div>
                      <strong className="uppercase text-[10px] block">1. Asistencia y Quórum:</strong>
                      <p className="pl-2 text-slate-700">{activeActa.desarrolloAsistencia}</p>
                    </div>
                    <div>
                      <strong className="uppercase text-[10px] block">2. Revisión Acta Anterior:</strong>
                      <p className="pl-2 text-slate-700">{activeActa.desarrolloActaAnterior}</p>
                    </div>
                    <div>
                      <strong className="uppercase text-[10px] block">3. Temas Tratados (Documentos Independientes):</strong>
                      <p className="pl-2 text-slate-700 whitespace-pre-line">{activeActa.desarrolloTemas}</p>
                    </div>
                    <div>
                      <strong className="uppercase text-[10px] block">4. Compromisos y Tareas Pactadas:</strong>
                      <p className="pl-2 text-slate-800 font-medium whitespace-pre-line">{activeActa.desarrolloCompromisos}</p>
                    </div>
                  </div>

                  {/* Firmas */}
                  <div>
                    <h5 className="font-bold uppercase text-[10px] mb-1">Registro de Firmas</h5>
                    <table className="w-full border-collapse border border-slate-400 text-[10px]">
                      <tbody>
                        {activeActa.firmas.map((f, idx) => (
                          <tr key={idx} className="border-b border-slate-300">
                            <td className="p-1.5 border-r border-slate-300">{f.nombre}</td>
                            <td
                              className={`p-1.5 font-mono font-bold text-[9px] ${
                                f.estado.includes('FIRMADO') ? 'text-emerald-800' : 'text-amber-800'
                              }`}
                            >
                              {f.estado}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* p03: Sugerencias de corrección registradas */}
                  {activeActa.sugerencias?.length > 0 && (
                    <div className="border border-amber-300 bg-amber-50/70 rounded-lg p-2.5 space-y-1.5">
                      <h5 className="font-bold text-[10px] uppercase text-amber-900">
                        Sugerencias de Corrección ({activeActa.sugerencias.length})
                      </h5>
                      {activeActa.sugerencias.map((s) => (
                        <div key={s.id} className="bg-white p-2 rounded border border-amber-200 text-[11px]">
                          <div className="flex justify-between text-[10px] text-slate-500 font-semibold">
                            <span>{s.autor}</span>
                            <span>{s.fecha}</span>
                          </div>
                          <p className="text-slate-800 mt-0.5">{s.texto}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Footer: p07 - Only Admin can download/print; COPASST member is read-only */}
            <div className="pt-3 mt-3 border-t border-slate-200 flex flex-wrap justify-between items-center gap-2">
              <span className="text-[11px] text-slate-500 font-mono">
                {isAdmin
                  ? 'Formato FT-SST-014 • Descarga habilitada para Administrador'
                  : 'Vista de Miembro COPASST — Descarga e impresión restringidas a Administradores'}
              </span>

              {isAdmin && (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      showToast('Descargando plantilla en blanco FT-SST-014 (DOCX / PDF)...')
                    }
                    className="px-3 py-1.5 border border-slate-300 text-slate-700 text-xs font-bold rounded-lg hover:bg-slate-100 flex items-center gap-1.5"
                  >
                    <FileDown className="w-4 h-4" />
                    Formato en Blanco
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      showToast(`Descargando copia legal certificada del Acta N.º ${activeActa.number} (SHA-256)...`)
                    }
                    className="px-3.5 py-1.5 bg-slate-900 text-white text-xs font-bold rounded-lg hover:bg-slate-800 flex items-center gap-1.5"
                  >
                    <Download className="w-4 h-4" />
                    Descargar Acta Oficial
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Right: Create Draft from Audio/Script (Admin only - 3 cols) */}
        {isAdmin && (
          <div className="lg:col-span-3 bg-white rounded-xl border border-slate-200 shadow-xs p-5 flex flex-col justify-between">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2">
                Crear nueva acta
              </h3>
              <p className="text-xs text-slate-500 mb-4">(Audio o Scripts de reunión)</p>
              <label className="block border-2 border-dashed border-brand-300 rounded-xl p-5 text-center bg-teal-50/40 hover:bg-teal-50 transition-colors cursor-pointer">
                <div className="w-12 h-12 mx-auto rounded-full bg-brand-100 text-brand-700 flex items-center justify-center mb-2">
                  <UploadCloud className="w-6 h-6" />
                </div>
                <p className="text-xs font-semibold text-slate-700">Subir Audio o Script</p>
                <p className="text-[11px] text-slate-500 mt-1">MP3, WAV, M4A, TXT o DOCX</p>
                <input
                  type="file"
                  accept=".mp3,.wav,.m4a,.txt,.docx"
                  className="hidden"
                  onChange={(e) => {
                    if (e.target.files?.[0]) setUploadedFileName(e.target.files[0].name);
                  }}
                />
              </label>

              {uploadedFileName && (
                <div className="mt-4 p-3 bg-emerald-50 border border-emerald-200 rounded-lg text-xs text-emerald-800 font-semibold">
                  Archivo cargado: {uploadedFileName} (Éxito estimado IA: 94.8%)
                </div>
              )}
            </div>

            <div className="mt-4 pt-3 border-t border-slate-100">
              <button
                type="button"
                onClick={() => generateDraftActaFromAudio(uploadedFileName)}
                className="w-full py-2.5 bg-brand-700 hover:bg-brand-800 text-white font-bold text-xs rounded-xl transition-colors flex items-center justify-center gap-2"
              >
                <Mic className="w-4 h-4" />
                Transcribir y generar borrador
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Modal Edit Acta (Admin only on non-approved) */}
      {editingActa && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 border border-slate-200 shadow-2xl max-h-[90vh] flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <h3 className="text-sm font-bold text-slate-900">Editar Acta N.º {editingActa.number} (FT-SST-014)</h3>
              <button type="button" onClick={() => setEditingActa(null)} className="p-1.5 rounded-full hover:bg-slate-100">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleSaveEdit} className="overflow-y-auto py-4 space-y-3 text-xs flex-1">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold mb-1">Fecha</label>
                  <input
                    type="text"
                    required
                    value={editingActa.fecha}
                    onChange={(e) => setEditingActa({ ...editingActa, fecha: e.target.value })}
                    className="w-full rounded-lg border-slate-300 text-xs"
                  />
                </div>
                <div>
                  <label className="block font-bold mb-1">Lugar</label>
                  <input
                    type="text"
                    required
                    value={editingActa.lugar}
                    onChange={(e) => setEditingActa({ ...editingActa, lugar: e.target.value })}
                    className="w-full rounded-lg border-slate-300 text-xs"
                  />
                </div>
              </div>
              <div>
                <label className="block font-bold mb-1">Temas Tratados</label>
                <textarea
                  rows={3}
                  value={editingActa.desarrolloTemas}
                  onChange={(e) => setEditingActa({ ...editingActa, desarrolloTemas: e.target.value })}
                  className="w-full rounded-lg border-slate-300 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block font-bold mb-1">Compromisos y Tareas (generan tareas en Panel de control)</label>
                <textarea
                  rows={3}
                  value={editingActa.desarrolloCompromisos}
                  onChange={(e) => setEditingActa({ ...editingActa, desarrolloCompromisos: e.target.value })}
                  className="w-full rounded-lg border-slate-300 text-xs font-mono"
                />
              </div>
              <label className="flex items-center gap-2 pt-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={markApproved}
                  onChange={(e) => setMarkApproved(e.target.checked)}
                  className="rounded border-slate-300 text-brand-700"
                />
                <span className="font-semibold text-slate-800">Aprobar y cerrar acta (bloqueará edición futura)</span>
              </label>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-200">
                <button type="button" onClick={() => setEditingActa(null)} className="px-4 py-2 border border-slate-300 rounded-lg font-semibold">
                  Cancelar
                </button>
                <button type="submit" className="px-5 py-2 bg-brand-700 text-white rounded-lg font-bold hover:bg-brand-800 flex items-center gap-1">
                  <Check className="w-4 h-4" />
                  Guardar Cambios
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* p03: Modal Sugerir Corrección en Borrador */}
      {suggestionOpen && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 border border-slate-200 shadow-2xl relative">
            <button
              type="button"
              onClick={() => setSuggestionOpen(false)}
              aria-label="Cerrar"
              className="absolute top-4 right-4 p-1.5 rounded-full hover:bg-slate-100"
            >
              <X className="w-4 h-4" />
            </button>
            <h3 className="text-sm font-bold text-slate-900 mb-1">Sugerir Corrección al Acta</h3>
            <p className="text-xs text-slate-600 mb-4">
              Reporte un error o información faltante en este borrador para que el Administrador lo corrija antes de la aprobación final.
            </p>
            <form onSubmit={handleSubmitSuggestion} className="space-y-3 text-xs">
              <textarea
                rows={4}
                required
                value={suggestionText}
                onChange={(e) => setSuggestionText(e.target.value)}
                placeholder="Describa la corrección o ajuste sugerido..."
                className="w-full rounded-lg border-slate-300 text-xs"
              />
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setSuggestionOpen(false)} className="px-4 py-2 border border-slate-300 rounded-lg font-semibold">
                  Cancelar
                </button>
                <button type="submit" className="px-4 py-2 bg-brand-700 text-white rounded-lg font-bold hover:bg-brand-800">
                  Enviar Sugerencia
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
