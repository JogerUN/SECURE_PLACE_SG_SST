# Guía Técnica de Migración: Del MVP Monolítico HTML a React Modular
**Plataforma SecurePlace SG-SST**  
*Proceso detallado de descomposición, resolución de observaciones (TO-DOs) y preparación para Backend*

---

## 1. Propósito y Alcance de la Migración

El primer MVP funcional de **SecurePlace SG-SST** nació como una Single-Page Application (SPA) monolítica en un único archivo HTML ([front-end/index.html](/SG-SST/front-end/index.html)) de más de 5,500 líneas. Aunque esto permitió validar rápidamente el diseño en Stitch y la cobertura inicial de Historias de Usuario, presentaba limitaciones críticas para escalar:

1. **Acoplamiento fuerte:** HTML, estilos CSS, estado global (`state`), base de datos simulada (`dbMock`) y lógica de negocio convivían en un mismo archivo.
2. **Dificultad para conectar un Backend real:** Las manipulaciones directas del DOM (`document.getElementById`, `innerHTML`) hacían propenso a errores sincronizar respuestas asíncronas de una API REST o GraphQL.
3. **Mantenibilidad en equipo:** Imposibilidad de trabajar en paralelo sobre distintos módulos sin generar conflictos en Git.

La migración hacia **React 19 + Vite + Tailwind CSS v3** en [front-end-react/](SST/front-end-react/) resuelve estos puntos **sin alterar ni romper el sistema monolítico anterior**, el cual permanece intacto en `front-end/`.

---

## 2. Arquitectura Modular Resultante

El código monolítico se descompuso siguiendo una arquitectura por responsabilidades:

```text
front-end-react/
├── public/
│   ├── _redirects                      # Regla SPA para Netlify
│   ├── logo_accesibilidad.svg          # Ícono flotante WCAG 2.2
│   ├── logo_secure_place.svg           # Logo institucional y marca de agua
│   └── logo_secure_place_relleno.svg
├── src/
│   ├── data/
│   │   └── mockDb.js                   # Repositorio mock estructurado (usuarios, empleados, actas, tareas, eventos)
│   ├── services/
│   │   └── api.js                      # Capa adaptadora para conectar el Backend (authService, dashboardService, etc.)
│   ├── context/
│   │   └── AppContext.jsx              # Estado global React (RBAC, vistas, notificaciones, tareas, modales)
│   ├── components/
│   │   ├── AccessibilityWidget.jsx     # Panel flotante WCAG 2.2 / NTC 5854 (contraste, fuente, foco)
│   │   ├── AuthModal.jsx               # Login RBAC para Administrador, Miembro COPASST y Empleado
│   │   ├── EmployeePdfPreviewModal.jsx # Visor protegido de Ficha PDF (solo lectura, sin descarga)
│   │   ├── Sidebar.jsx                 # Menú lateral responsive (expandido y mini-rail)
│   │   ├── TimePickerControl.jsx       # Selector horario intuitivo con botón X de cierre
│   │   ├── ToastBanner.jsx             # Notificaciones no bloqueantes en pantalla
│   │   └── Topbar.jsx                  # Cabecera con selector de rol y campana responsive
│   ├── pages/
│   │   ├── LandingPage.jsx             # Portal de bienvenida con efecto mecanográfico
│   │   ├── DashboardPage.jsx           # Panel de control: KPIs, calendario con confirmación y zona de tareas
│   │   ├── PerfilPage.jsx              # Mi Perfil con edición inline de alergias y foto automática
│   │   ├── EmpleadosPage.jsx           # Directorio de empleados con vista previa PDF protegida
│   │   ├── ReunionesPage.jsx           # Convocatorias COPASST con hora de inicio y fin
│   │   ├── ActasPage.jsx               # Visor oficial FT-SST-014, edición admin y sugerencias en borrador
│   │   ├── CapacitacionesPage.jsx      # Cronograma formativo con horarios visibles y cancelación
│   │   └── AutorreportePage.jsx        # Reportes de riesgos e incapacidades médicas
│   ├── App.jsx                         # Orquestador de vistas y modales globales
│   ├── index.css                       # Tailwind + tokens Material Design 3 + estilos WCAG
│   └── main.jsx                        # Punto de entrada ReactDOM
├── index.html                          # Carga Google Fonts (UNAL Ancizar Serif & Plus Jakarta Sans)
├── package.json
├── tailwind.config.js
└── vite.config.js
```

---

## 3. Proceso Paso a Paso de Conversión (Monolito $\rightarrow$ React)

### Paso 1: Inicialización del Entorno Vite + Tailwind CSS v3
En lugar de depender del script CDN de Tailwind (`cdn.tailwindcss.com`), se configuró **PostCSS + Tailwind CLI** en `tailwind.config.js` preservando exactamente los colores corporativos (`brand-50` a `brand-900`, `charcoal`), la tipografía **UNAL Ancizar Serif** y el plugin `@tailwindcss/forms`.

### Paso 2: Extracción de Datos y Capa de Servicios (`mockDb.js` y `api.js`)
* El objeto `dbMock` del monolito se extrajo a `src/data/mockDb.js`.
* Se creó `src/services/api.js` con funciones asíncronas (`authService.authenticate`, `dashboardService.computeKPIs`, `dashboardService.submitEventConfirmation`, `employeesService.updateHealthAllergies`, `actasService.addSuggestion`).
* **Cómo conectar el Backend:** Cuando el backend (Node/Express, FastAPI, Supabase o Firebase) esté listo, solo se deben reemplazar los cuerpos de las funciones en `src/services/api.js` por peticiones `fetch()` o `axios` sin tocar los componentes visuales.

### Paso 3: Gestión Centralizada de Estado (`AppContext.jsx`)
Se reemplazaron las manipulaciones imperativas del DOM (`document.getElementById(...).classList.toggle(...)`) por estado declarativo en React Context (`useApp()`):
* Controla `currentRole`, `currentUser`, `currentView`, `tasks`, `actas`, `capacitaciones`, `reuniones`, `autorreportes` y `eventConfirmations`.
* Implementa `createTasksFromActa()` para generar tareas automáticamente cada vez que se crea o edita un acta.

### Paso 4: Descomposición en Componentes y Vistas
* Cada `<section id="view-...">` del HTML monolítico pasó a ser un componente independiente en `src/pages/`.
* Los controles transversales (`Sidebar`, `Topbar`, `AuthModal`, `AccessibilityWidget`) pasaron a `src/components/`.
* Se reemplazaron los `alert()` nativos por notificaciones suaves (`ToastBanner.jsx`) y modales accesibles con atributo `role="dialog"`.

---

## 4. Registro de Correcciones Aplicadas (Tabla de TO-DOs)

Todas las observaciones levantadas en la revisión del MVP quedaron resueltas dentro de la versión modular en React:

| ID | Hallazgo / Observación | Solución Implementada en React | Archivo(s) |
| :--- | :--- | :--- | :--- |
| **p01** | Cambiar texto "Mi dashboard" a **"Panel de control"**. | Actualizadas las etiquetas de navegación en el menú lateral para todos los roles y el botón principal del portal. | `Sidebar.jsx`, `LandingPage.jsx` |
| **p02** | Permitir editar alergias relevantes recientes en "Mi perfil". | Agregado botón **Editar Alergias** y editor inline en la tarjeta *Antecedentes Médicos & Alergias Relevantes* conectado a `employeesService`. | `PerfilPage.jsx`, `AppContext.jsx` |
| **p03** | Capacitaciones y reuniones COPASST deben tener **hora de inicio y hora final** (no necesario en revisión de extintores). | Añadidos campos y badges de horario (`horaInicio` - `horaFin`) en reuniones y capacitaciones. Los eventos de inspección de extintores omiten horario. | `mockDb.js`, `ReunionesPage.jsx`, `CapacitacionesPage.jsx`, `DashboardPage.jsx` |
| **p03 (Actas)** | Permitir al empleado/miembro hacer **sugerencias de corrección** cuando un acta está en borrador. | Botón **Sugerir Corrección** y modal dedicado visibles cuando el acta está en estado `Borrador` o `En proceso`, listando las sugerencias en el visor. | `ActasPage.jsx`, `AppContext.jsx` |
| **p04** | En el dashboard, formulario de confirmación obligatoria con motivos de inasistencia. | Al hacer clic en un evento obligatorio del calendario se abre el modal con campos: Nombre, Apellido, Cédula, Asistencia (`Sí` / `No`) y Motivo (`Incapacidad`, `Vacaciones`, `Viaje`, `Otro`). | `DashboardPage.jsx`, `api.js` |
| **p04 (UI Hora)** | Hora en capacitaciones poco visible y calendario/selector difícil de cerrar. | Badge de horario de alto contraste y componente `TimePickerControl` con grilla rápida de horas y botón explícito **`✕`** para cerrar. | `TimePickerControl.jsx`, `CapacitacionesPage.jsx` |
| **p05** | Ver ficha del empleado sin poder descargarla (botón "Ver ficha PDF" con ícono de ojo). | Reemplazado por botón **Ver ficha PDF** con ícono `Eye` (`lucide-react`), que abre `EmployeePdfPreviewModal` en modo solo lectura sin descarga. | `PerfilPage.jsx`, `EmpleadosPage.jsx`, `EmployeePdfPreviewModal.jsx` |
| **p06** | Campana de notificaciones en móvil se sale de la pantalla. | Menú desplegable adaptado con `fixed inset-x-4 top-16 sm:absolute sm:w-80` para ajustarse al ancho de cualquier teléfono. | `Topbar.jsx` |
| **p07 (Roles)** | Sólo miembros del COPASST ven actas (sin imprimir/descargar); Administradores sí descargan. | Añadido el rol **`copasst` (Miembro del COPASST)** en login y selector de rol. Los empleados regulares no ven Actas; los miembros COPASST ven Actas sin botones de descarga. | `mockDb.js`, `Sidebar.jsx`, `Topbar.jsx`, `ActasPage.jsx`, `AuthModal.jsx` |
| **p07 (Actas)** | Diferenciar **"Plan de Trabajo Anual"** y **"Presupuesto Anual"** como documentos distintos. | Corregidos los textos y agenda de las actas 001 y 003 para tratarlos explícitamente como dos documentos separados. | `mockDb.js` |
| **p08** | Diferenciar eventos y tareas pendientes; crear tareas automáticamente al generar actas. | Panel independiente **Compromisos & Tareas de Actas** en el Panel de control (separado del calendario), dividido en *Por hacer* y *Completadas*, alimentado automáticamente al generar o editar actas. | `DashboardPage.jsx`, `ActasPage.jsx`, `AppContext.jsx` |
| **p09** | Botón de "Generar autorreporte" poco visible (verde) $\rightarrow$ cambiar a rojo. | Cambiado a rojo de alto contraste (`bg-rose-700 hover:bg-rose-800 text-white`) en Landing, Panel de control, Perfil y Autorreporte. | `LandingPage.jsx`, `DashboardPage.jsx`, `PerfilPage.jsx`, `AutorreportePage.jsx` |
| **p10** | Botón "Cancelar capacitación" en verde $\rightarrow$ cambiar a rojo. | Cambiado a botón rojo sólido (`bg-rose-700 hover:bg-rose-800 text-white`) con modal funcional para anular sesiones programadas. | `CapacitacionesPage.jsx` |

---

## 5. Cómo Ejecutar y Desplegar el Proyecto React

### Desarrollo Local
```bash
cd front-end-react
npm install
npm run dev
```

### Compilación para Producción (Netlify / Hosting Estático)
```bash
cd front-end-react
npm run build
```
Esto genera la carpeta optimizada `front-end-react/dist/`, lista para publicarse en Netlify sin romper el prototipo monolítico original ubicado en `front-end/`.
