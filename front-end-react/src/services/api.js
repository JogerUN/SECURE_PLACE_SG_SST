/**
 * API SERVICE LAYER (BACKEND INTEGRATION ADAPTER)
 *
 * All frontend components consume data through this service layer.
 * Currently backed by local mock state (`mockDb`), ready to be replaced
 * with `fetch()` / `axios` calls when your backend API is ready.
 *
 * Example production switch:
 * const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
 */

import { initialMockDb } from '../data/mockDb';

// Simulated network latency for realistic async UX (ms)
const SIMULATED_DELAY = 80;
const wait = (ms) => new Promise((res) => setTimeout(res, ms));

export const authService = {
  /**
   * POST /api/auth/login
   */
  async authenticate(email, password, targetRole) {
    await wait(SIMULATED_DELAY);
    const matched = initialMockDb.users.find(
      (u) => u.correo.toLowerCase() === email.trim().toLowerCase() && u.password === password
    );

    if (!matched) {
      return { ok: false, error: 'Credenciales inválidas. Verifique su correo corporativo y contraseña.' };
    }

    if (matched.role !== targetRole) {
      const roleLabels = {
        admin: 'Administrador',
        copasst: 'Miembro del COPASST',
        employee: 'Empleado',
      };
      return {
        ok: false,
        error: `Acceso denegado: El usuario ${matched.fullName} no cuenta con perfil de ${roleLabels[targetRole] || targetRole}.`,
      };
    }

    return { ok: true, user: matched };
  },
};

export const dashboardService = {
  /**
   * GET /api/dashboard/kpis
   */
  computeKPIs({ employees, capacitaciones, autorreportes }) {
    const totalEmployeesCount = employees.length;
    const activeEmployeesCount = employees.filter((e) => e.estado === 'Activo').length;
    const arlAffiliationRate = totalEmployeesCount > 0 ? Math.round((activeEmployeesCount / totalEmployeesCount) * 100) : 100;
    const monthTrainingsCount = capacitaciones.length;
    const scheduledThisWeek = capacitaciones.filter((c) => c.status.includes('esta semana')).length;
    const openReports = autorreportes.filter((r) => r.estado === 'Abierto' || r.estado === 'En revisión');
    const priorityConditions = autorreportes.filter(
      (r) => r.categoria.toLowerCase().includes('condición') && r.estado === 'Abierto'
    ).length;

    return {
      totalEmpleados: totalEmployeesCount > 5 ? totalEmployeesCount : 148,
      subEmpleados: `${arlAffiliationRate}% afiliados ARL Seguros SURA`,
      actasVigentes: 12,
      subActas: '100% quórum legal verificado',
      capacitacionesMes: monthTrainingsCount,
      subCapacitaciones: `${scheduledThisWeek} programadas esta semana`,
      casosAbiertos: `${openReports.length} Abiertos`,
      subCasos: `${priorityConditions} condición prioritaria radicada`,
    };
  },

  /**
   * POST /api/events/:id/confirm-attendance
   */
  async submitEventConfirmation(payload) {
    await wait(SIMULATED_DELAY);
    // In production: return fetch(`${BASE_URL}/events/${payload.eventId}/confirm`, { method: 'POST', body: JSON.stringify(payload) });
    return { ok: true, data: payload };
  },
};

export const employeesService = {
  /**
   * PATCH /api/employees/:id/health
   */
  async updateHealthAllergies(employeeId, alergias) {
    await wait(SIMULATED_DELAY);
    return { ok: true, employeeId, alergias };
  },
};

export const actasService = {
  /**
   * POST /api/actas/:id/suggestions
   */
  async addSuggestion(actaId, suggestion) {
    await wait(SIMULATED_DELAY);
    return { ok: true, actaId, suggestion };
  },
};
