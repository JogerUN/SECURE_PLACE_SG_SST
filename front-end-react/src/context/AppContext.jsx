import React, { createContext, useContext, useState } from 'react';
import { initialMockDb } from '../data/mockDb';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [currentRole, setCurrentRole] = useState('admin'); // 'admin' | 'copasst' | 'employee'
  const [currentView, setCurrentView] = useState('landing');
  const [currentUser, setCurrentUser] = useState(initialMockDb.users[0]);
  const [userPhotoUrl, setUserPhotoUrl] = useState(null);

  const [employees, setEmployees] = useState(initialMockDb.employees);
  const [actas, setActas] = useState(initialMockDb.actas);
  const [tasks, setTasks] = useState(initialMockDb.tasks);
  const [reuniones, setReuniones] = useState(initialMockDb.reuniones);
  const [capacitaciones, setCapacitaciones] = useState(initialMockDb.capacitaciones);
  const [autorreportes, setAutorreportes] = useState(initialMockDb.autorreportes);
  const [calendarEvents, setCalendarEvents] = useState(initialMockDb.calendarEvents);
  const [eventConfirmations, setEventConfirmations] = useState({});

  const [selectedEmployeeId, setSelectedEmployeeId] = useState(1);
  const [selectedActaId, setSelectedActaId] = useState(1);

  // Modals state
  const [authModalTargetRole, setAuthModalTargetRole] = useState(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [pdfPreviewEmployee, setPdfPreviewEmployee] = useState(null);
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => {
      setToast((prev) => (prev?.message === message ? null : prev));
    }, 4500);
  };

  const navigateToView = (viewId) => {
    setCurrentView(viewId);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const applyAuthenticatedUser = (user) => {
    setCurrentUser(user);
    setCurrentRole(user.role);
    setUserPhotoUrl(null);

    // Redirect if current view is restricted for the new role
    if (user.role === 'employee' && ['empleados', 'reuniones', 'capacitaciones', 'actas'].includes(currentView)) {
      setCurrentView('dashboard');
    } else if (user.role === 'copasst' && ['empleados', 'reuniones', 'capacitaciones'].includes(currentView)) {
      setCurrentView('dashboard');
    }
    showToast(`¡Autenticación exitosa! Bienvenido(a) ${user.fullName} (${user.rol}).`);
  };

  // p02: Allow user to edit medical history / recent allergies in "Mi perfil"
  const updateCurrentUserAllergies = (newAllergies) => {
    setCurrentUser((prev) => ({
      ...prev,
      datos_salud: {
        ...prev.datos_salud,
        alergias: newAllergies,
      },
    }));
    showToast('Antecedentes médicos y alergias actualizados correctamente.');
  };

  // p08: Automatically create tasks from Acta commitments
  const createTasksFromActa = (actaNumber, compromisosText) => {
    if (!compromisosText) return;
    const lines = compromisosText
      .split('\n')
      .map((l) => l.replace(/^[-•*]\s*/, '').trim())
      .filter((l) => l.length > 5);

    const newTasks = lines.map((line, idx) => ({
      id: `TSK-${Date.now().toString().slice(-4)}-${idx + 1}`,
      actaNumber,
      title: line,
      responsable: 'Por asignar / Comité SST',
      plazo: 'Próxima sesión',
      estado: 'pendiente',
    }));

    if (newTasks.length > 0) {
      setTasks((prev) => [...newTasks, ...prev]);
    }
  };

  const toggleTaskStatus = (taskId) => {
    setTasks((prev) =>
      prev.map((t) =>
        t.id === taskId ? { ...t, estado: t.estado === 'pendiente' ? 'completada' : 'pendiente' } : t
      )
    );
  };

  // p03 (Actas): Add correction suggestion from employee/COPASST on draft actas
  const addActaSuggestion = (actaId, texto) => {
    const now = new Date();
    const fechaStr = `${now.getDate().toString().padStart(2, '0')}/${(now.getMonth() + 1)
      .toString()
      .padStart(2, '0')}/${now.getFullYear()} ${now.getHours().toString().padStart(2, '0')}:${now
      .getMinutes()
      .toString()
      .padStart(2, '0')}`;

    const newSuggestion = {
      id: `SUG-${Date.now().toString().slice(-4)}`,
      autor: currentUser.fullName,
      fecha: fechaStr,
      texto,
    };

    setActas((prev) =>
      prev.map((a) =>
        a.id === actaId ? { ...a, sugerencias: [...(a.sugerencias || []), newSuggestion] } : a
      )
    );
    showToast('Sugerencia de corrección enviada al Administrador para revisión.');
  };

  const updateActa = (updatedActa) => {
    setActas((prev) => prev.map((a) => (a.id === updatedActa.id ? updatedActa : a)));
    createTasksFromActa(updatedActa.number, updatedActa.desarrolloCompromisos);
    showToast(`Acta N.º ${updatedActa.number} actualizada y tareas sincronizadas.`);
  };

  const generateDraftActaFromAudio = (fileName) => {
    const nextNum = String(actas.length + 1).padStart(3, '0');
    const newActa = {
      id: actas.length + 1,
      number: nextNum,
      formCode: 'FT-SST-014',
      version: '002',
      emissionDate: 'Abril 12 de 2021',
      title: `ACTA DE REUNIÓN DEL COPASST N.º ${nextNum}`,
      listTitle: `Acta ${nextNum} - Transcripción IA (Borrador)`,
      committee: 'COPASST',
      fecha: 'Hoy (Generada por IA)',
      lugar: 'Sala de Juntas Principal',
      horaIni: '09:00 AM',
      horaFin: '10:30 AM',
      status: 'Borrador',
      quorum: '100% Verificado',
      asistentesCount: 4,
      subLabel: `Generada desde: ${fileName || 'audio_sesion.mp3'}`,
      agenda: '1. Verificación asistencia\n2. Seguimiento Plan de Trabajo Anual\n3. Revisión Presupuesto Anual\n4. Compromisos',
      asistentes: 'Carlos Rodríguez\nElena Salazar M.\nRoberto Camargo\nDiana Marcela Torres',
      cargos: 'Presidente COPASST\nSecretaria COPASST\nVocal Principal\nVocal Suplente',
      desarrolloAsistencia: 'Quórum completo verificado automáticamente.',
      desarrolloActaAnterior: 'Sin observaciones pendientes del periodo anterior.',
      desarrolloTemas: 'Transcripción automática completada. Pendiente validación humana de acuerdos.',
      desarrolloSeguimiento: 'Revisión de extintores y señalización de pasillos.',
      desarrolloIndicadores: 'Cero accidentes graves reportados en el periodo.',
      desarrolloCompromisos: `- Validar señalización de emergencia en bodega: Elena Salazar (Plazo: 7 días)\n- Actualizar matriz de EPP para mantenimiento: Carlos Rodríguez (Plazo: 15 días)`,
      desarrolloProxReunion: 'Por definir en próxima convocatoria.',
      firmas: [
        { nombre: 'Carlos Rodríguez (Presidente COPASST)', estado: '[BORRADOR EN EDICIÓN - SIN FIRMA]' },
        { nombre: 'Elena Salazar M. (Secretaria COPASST)', estado: '[BORRADOR EN EDICIÓN - SIN FIRMA]' },
      ],
      sugerencias: [],
    };
    setActas((prev) => [newActa, ...prev]);
    setSelectedActaId(newActa.id);
    createTasksFromActa(nextNum, newActa.desarrolloCompromisos);
    showToast(`Borrador Acta N.º ${nextNum} y tareas asociadas creados automáticamente.`);
  };

  const addReunion = (reunion) => {
    setReuniones((prev) => [reunion, ...prev]);
    const dayNum = parseInt(reunion.fecha.split('/')[0], 10) || 24;
    setCalendarEvents((prev) => [
      ...prev,
      {
        id: `EVT-${Date.now()}`,
        day: dayNum,
        month: 5,
        title: reunion.titulo,
        type: 'copasst',
        label: 'COPASST',
        horaInicio: reunion.horaInicio,
        horaFin: reunion.horaFin,
        confirmacionObligatoria: true,
        descripcion: `${reunion.tipo} — ${reunion.lugar}`,
      },
    ]);
    showToast('Reunión COPASST agendada con hora de inicio y fin.');
  };

  const addCapacitacion = (cap) => {
    setCapacitaciones((prev) => [cap, ...prev]);
    const dayNum = parseInt(cap.date.split('/')[0], 10) || 20;
    setCalendarEvents((prev) => [
      ...prev,
      {
        id: `EVT-${Date.now()}`,
        day: dayNum,
        month: 5,
        title: cap.title,
        type: 'capacitacion',
        label: 'Capacitación',
        horaInicio: cap.horaInicio,
        horaFin: cap.horaFin,
        confirmacionObligatoria: true,
        descripcion: `Facilitador: ${cap.facilitador}`,
      },
    ]);
    showToast('Capacitación publicada en el cronograma con horario visible.');
  };

  const cancelCapacitacion = (capId) => {
    setCapacitaciones((prev) =>
      prev.map((c) => (c.id === capId ? { ...c, status: 'Cancelada' } : c))
    );
    showToast('Capacitación cancelada. Se notificará a los inscritos.', 'warning');
  };

  const addAutorreporte = (rep) => {
    setAutorreportes((prev) => [rep, ...prev]);
    showToast(`¡Autorreporte radicado con éxito! Radicado: ${rep.id}`);
  };

  const updateEmployee = (updatedEmp) => {
    setEmployees((prev) => prev.map((e) => (e.id === updatedEmp.id ? updatedEmp : e)));
    showToast(`Ficha de ${updatedEmp.name} actualizada.`);
  };

  const saveEventConfirmation = (eventId, payload) => {
    setEventConfirmations((prev) => ({
      ...prev,
      [eventId]: payload,
    }));
    showToast(
      payload.asistencia === 'si'
        ? 'Asistencia confirmada exitosamente.'
        : `Inasistencia registrada (Motivo: ${payload.motivo}).`
    );
  };

  return (
    <AppContext.Provider
      value={{
        currentRole,
        currentView,
        currentUser,
        userPhotoUrl,
        setUserPhotoUrl,
        employees,
        actas,
        tasks,
        reuniones,
        capacitaciones,
        autorreportes,
        calendarEvents,
        eventConfirmations,
        selectedEmployeeId,
        setSelectedEmployeeId,
        selectedActaId,
        setSelectedActaId,
        authModalTargetRole,
        setAuthModalTargetRole,
        reportModalOpen,
        setReportModalOpen,
        pdfPreviewEmployee,
        setPdfPreviewEmployee,
        toast,
        showToast,
        navigateToView,
        applyAuthenticatedUser,
        updateCurrentUserAllergies,
        toggleTaskStatus,
        addActaSuggestion,
        updateActa,
        generateDraftActaFromAudio,
        addReunion,
        addCapacitacion,
        cancelCapacitacion,
        addAutorreporte,
        updateEmployee,
        saveEventConfirmation,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
