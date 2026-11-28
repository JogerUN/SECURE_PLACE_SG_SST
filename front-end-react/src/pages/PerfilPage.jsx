import React, { useState, useRef } from 'react';
import { Eye, Camera, User, FileText, Heart, BarChart2, Plus, Pencil, Check, X } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { employeesService } from '../services/api';

export default function PerfilPage() {
  const {
    currentUser,
    userPhotoUrl,
    setUserPhotoUrl,
    setPdfPreviewEmployee,
    updateCurrentUserAllergies,
    setAuthModalTargetRole,
    currentRole,
    navigateToView,
    setReportModalOpen,
    showToast,
  } = useApp();

  const fileInputRef = useRef(null);

  // p02: Inline editing for "Antecedentes Médicos & Alergias Relevantes"
  const [editingAllergies, setEditingAllergies] = useState(false);
  const [allergiesDraft, setAllergiesDraft] = useState(currentUser.datos_salud?.alergias || '');

  const handlePhotoChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      setUserPhotoUrl(ev.target.result);
      showToast('Foto de perfil actualizada exitosamente.');
    };
    reader.readAsDataURL(file);
  };

  const handleSaveAllergies = async () => {
    await employeesService.updateHealthAllergies(currentUser.id_empleado, allergiesDraft);
    updateCurrentUserAllergies(allergiesDraft);
    setEditingAllergies(false);
  };

  const socio = currentUser.datos_sociodemograficos || {};
  const salud = currentUser.datos_salud || {};
  const psi = currentUser.datos_psicosociales || {};
  const contratoParts = (currentUser.contrato_modalidad || '').split('•');

  return (
    <section className="space-y-6" data-purpose="view-perfil" id="view-perfil">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Perfil de Usuario &amp; Ficha de Empleado</h2>
          <p className="text-xs text-slate-500">
            Información personal, sociodemográfica, contractual y médica en el SG-SST
          </p>
        </div>
        <div className="flex items-center gap-2">
          {/* p05: "Ver ficha PDF" with Eye icon (read-only preview, no download) */}
          <button
            type="button"
            onClick={() => setPdfPreviewEmployee(currentUser)}
            className="px-4 py-2 border border-slate-300 rounded-xl text-xs font-bold text-slate-800 hover:bg-slate-50 flex items-center gap-1.5 transition-colors shadow-xs"
          >
            <Eye className="w-4 h-4 text-brand-700" />
            Ver ficha PDF
          </button>
        </div>
      </div>

      {/* Profile Header Card */}
      <div className="m3-surface p-6 sm:p-8">
        <div className="flex flex-col sm:flex-row items-center sm:items-start gap-6">
          <div className="relative group flex-shrink-0">
            <div className="w-24 h-24 sm:w-28 sm:h-28 rounded-3xl bg-brand-700 text-white font-extrabold text-3xl sm:text-4xl flex items-center justify-center border-4 border-white shadow-md tracking-wider overflow-hidden">
              {userPhotoUrl ? (
                <img src={userPhotoUrl} alt="Foto de perfil" className="w-full h-full object-cover" />
              ) : (
                currentUser.initials
              )}
            </div>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              title="Cargar / Cambiar foto de perfil"
              className="absolute bottom-1 right-1 p-2 rounded-xl bg-slate-900/80 hover:bg-slate-900 text-white shadow-md transition-all group-hover:scale-105"
            >
              <Camera className="w-4 h-4" />
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handlePhotoChange}
            />
          </div>

          <div className="flex-1 text-center sm:text-left space-y-2 w-full">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h3 className="text-xl sm:text-2xl font-extrabold text-slate-900">
                  {currentUser.nombres} {currentUser.apellidos}
                </h3>
                <p className="text-xs text-slate-600 font-semibold">
                  {currentUser.cargo} • Sede Principal
                </p>
              </div>
              <div className="flex items-center justify-center sm:justify-end gap-2 flex-wrap">
                <span className="badge-status bg-emerald-100 text-emerald-900 text-xs font-bold">
                  Activo Laboralmente
                </span>
                <span className="badge-status bg-brand-100 text-brand-900 text-xs font-bold">
                  Rol: {currentUser.rol}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-3 text-xs text-slate-600 border-t border-slate-100">
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">Correo Corporativo</span>
                <span className="font-bold text-slate-800">{currentUser.correo}</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">Cédula de Ciudadanía</span>
                <span className="font-bold text-slate-800">{currentUser.cedula}</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">ID Empleado DB</span>
                <span className="font-mono font-bold text-brand-800">EMP-00{currentUser.id_empleado}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Datos Sociodemográficos */}
          <div className="m3-surface p-6">
            <div className="flex items-center gap-2.5 pb-3 mb-4 border-b border-slate-100">
              <div className="w-8 h-8 rounded-lg bg-teal-50 text-brand-800 flex items-center justify-center">
                <User className="w-4 h-4" />
              </div>
              <h4 className="text-sm font-bold text-slate-900">Datos Sociodemográficos</h4>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Edad &amp; Género</span>
                <span className="font-bold text-slate-800">{socio.edad} años / {socio.genero}</span>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Nivel de Escolaridad</span>
                <span className="font-bold text-slate-800">{socio.escolaridad}</span>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Estrato &amp; Estado Civil</span>
                <span className="font-bold text-slate-800">{socio.estratoCivil}</span>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Contacto de Emergencia</span>
                <span className="font-bold text-slate-800">{socio.emergencia}</span>
              </div>
            </div>
          </div>

          {/* Contrato & ARL */}
          <div className="m3-surface p-6">
            <div className="flex items-center gap-2.5 pb-3 mb-4 border-b border-slate-100">
              <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-800 flex items-center justify-center">
                <FileText className="w-4 h-4" />
              </div>
              <h4 className="text-sm font-bold text-slate-900">Contrato, Modalidad &amp; Afiliación ARL</h4>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Tipo de Contrato</span>
                <span className="font-bold text-slate-800">{contratoParts[0]?.trim() || 'Término Indefinido'}</span>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Modalidad de Trabajo</span>
                <span className="font-bold text-slate-800">{contratoParts[1]?.trim() || 'Presencial'}</span>
              </div>
              <div className="sm:col-span-2 p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Entidad ARL Afiliada</span>
                <span className="font-bold text-slate-800">{currentUser.arl_info}</span>
              </div>
            </div>
          </div>

          {/* Salud Ocupacional + p02 Editable Allergies */}
          <div className="m3-surface p-6">
            <div className="flex items-center gap-2.5 pb-3 mb-4 border-b border-slate-100">
              <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-800 flex items-center justify-center">
                <Heart className="w-4 h-4" />
              </div>
              <h4 className="text-sm font-bold text-slate-900">Datos de Salud Ocupacional &amp; Aptitud Médica</h4>
            </div>

            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between p-3 rounded-xl bg-emerald-50/60 border border-emerald-200 gap-2">
                <div>
                  <span className="font-bold text-emerald-950 block">Examen Médico Periódico Ocupacional</span>
                  <span className="text-[11px] text-emerald-800">{salud.examenPeriodico}</span>
                </div>
                <span className="badge-status bg-emerald-200/80 text-emerald-950 font-bold text-[10px] flex-shrink-0">
                  {salud.conceptoAptitud}
                </span>
              </div>

              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <span className="text-slate-500 block text-[10px] uppercase font-bold">Recomendaciones Ergonómicas / Laborales</span>
                <p className="font-medium text-slate-800 mt-0.5">{salud.recomendaciones}</p>
              </div>

              {/* p02: Editable Antecedentes Médicos & Alergias Relevantes */}
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-slate-700 text-[10px] uppercase font-bold">
                    Antecedentes Médicos &amp; Alergias Relevantes
                  </span>
                  {!editingAllergies && (
                    <button
                      type="button"
                      onClick={() => {
                        setAllergiesDraft(salud.alergias || '');
                        setEditingAllergies(true);
                      }}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-700 hover:bg-brand-800 text-white text-[11px] font-bold transition-colors"
                    >
                      <Pencil className="w-3 h-3" />
                      Editar Alergias
                    </button>
                  )}
                </div>

                {editingAllergies ? (
                  <div className="space-y-2 mt-2">
                    <textarea
                      rows={3}
                      value={allergiesDraft}
                      onChange={(e) => setAllergiesDraft(e.target.value)}
                      placeholder="Registre nuevas alergias, medicamentos o antecedentes médicos recientes..."
                      className="w-full rounded-lg border-slate-300 text-xs p-2 focus:border-brand-700 focus:ring-brand-700 bg-white"
                    />
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setEditingAllergies(false)}
                        className="px-3 py-1.5 rounded-lg border border-slate-300 text-slate-700 font-semibold hover:bg-slate-100 flex items-center gap-1"
                      >
                        <X className="w-3.5 h-3.5" />
                        Cancelar
                      </button>
                      <button
                        type="button"
                        onClick={handleSaveAllergies}
                        className="px-3.5 py-1.5 rounded-lg bg-brand-700 text-white font-bold hover:bg-brand-800 flex items-center gap-1"
                      >
                        <Check className="w-3.5 h-3.5" />
                        Guardar
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="font-medium text-slate-800 mt-0.5">{salud.alergias}</p>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          <div className="m3-surface p-6">
            <div className="flex items-center gap-2.5 pb-3 mb-4 border-b border-slate-100">
              <div className="w-8 h-8 rounded-lg bg-purple-50 text-purple-800 flex items-center justify-center">
                <BarChart2 className="w-4 h-4" />
              </div>
              <h4 className="text-sm font-bold text-slate-900">Batería Riesgo Psicosocial</h4>
            </div>
            <div className="space-y-3 text-xs">
              <div className="flex justify-between items-center py-1.5 border-b border-slate-100">
                <span className="text-slate-600">Fecha Aplicación Oficial:</span>
                <strong className="text-slate-900">{psi.fecha}</strong>
              </div>
              <div className="flex justify-between items-center py-1.5 border-b border-slate-100">
                <span className="text-slate-600">Nivel Intralaboral:</span>
                <span className="badge-status bg-emerald-100 text-emerald-900 font-bold">{psi.intra}</span>
              </div>
              <div className="flex justify-between items-center py-1.5 border-b border-slate-100">
                <span className="text-slate-600">Nivel Extralaboral:</span>
                <span className="badge-status bg-amber-100 text-amber-900 font-bold">{psi.extra}</span>
              </div>
              <div className="flex justify-between items-center py-1.5">
                <span className="text-slate-600">Próxima Aplicación:</span>
                <strong className="text-brand-800">{psi.prox}</strong>
              </div>
            </div>
          </div>

          <div className="m3-surface p-6">
            <h4 className="text-sm font-bold text-slate-900 mb-3 pb-2 border-b border-slate-100">
              Configuración de la Cuenta
            </h4>
            <div className="space-y-3 text-xs">
              <button
                type="button"
                onClick={() => setAuthModalTargetRole(currentRole === 'admin' ? 'employee' : 'admin')}
                className="w-full py-2 px-3 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-800 font-bold flex items-center justify-between transition-colors"
              >
                <span>Alternar Rol con Verificación</span>
                <span className="text-[10px] text-brand-800">RBAC Activo &rarr;</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  navigateToView('autorreporte');
                  setReportModalOpen(true);
                }}
                className="w-full py-2.5 px-3 rounded-xl bg-rose-700 hover:bg-rose-800 text-white font-bold text-xs flex items-center gap-2 transition-colors"
              >
                <Plus className="w-4 h-4" />
                Generar Autorreporte
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
