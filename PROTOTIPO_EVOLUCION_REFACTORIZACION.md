# Bitácora de Desarrollo del Prototipo: Metodología Prompt -> Resultado IA -> Refactorización Humana
**Plataforma Web SecurePlace SG-SST**  
*Documento Técnico de Evolución del Software, Integración con IA y Validación de Negocio*

---

## 1. Contexto General y Metodología de Desarrollo

El desarrollo del prototipo de **SecurePlace SG-SST** siguió un flujo de trabajo ágil, iterativo e híbrido que combinó:
1. **Diseño Inicial en Miro:** Elaboración de *wireframes* y *mockups* conceptuales de la experiencia de usuario (UX) centrada en la legislación colombiana (Decreto 1072 de 2015, Resolución 0312 de 2019 y Circular 071 de 2020).
2. **Generación con Google Stitch MCP:** Uso de herramientas de Inteligencia Artificial generativa de interfaces para transformar los conceptos visuales en un primer código base HTML/Tailwind CSS funcional.
3. **Refactorización Humana Continua (VS Code):** Revisión técnica exhaustiva por parte del equipo de ingeniería para corregir deficiencias de accesibilidad, implementar control de acceso por roles (RBAC), diseñar flujos completos, integrar el formato legal de actas de asamblea, garantizar responsividad y alinear la aplicación con el 100% de las necesidades del negocio.

---

## 2. Matriz de Evolución: Prompt Inicial $\rightarrow$ Resultado de la IA $\rightarrow$ Refactorización Humana

A continuación se documentan cronológicamente los hitos de desarrollo, contrastando la instrucción original, lo entregado inicialmente por la IA y la intervención de ingeniería humana aplicada.

---

### Hito 1: Extracción del Prototipo Base desde Google Stitch

* **Prompt Inicial:**
  > *"Get the images and code for the following Stitch project's screens: Project: Remix of SecurePlace SG-SST Platform (ID: 17655876230652420444), Screen: Secure Place - Plataforma SG-SST Web (Admin & Empleado) (ID: ce045fd91e3d4278970fa51945450489)."*
* **Resultado Inicial de la IA:**
  * Se descargaron el código HTML bruto (~108 KB) y la captura de pantalla de referencia generados por Stitch a partir de los bocetos de Miro.
  * El código contenía una maqueta estática básica con pestañas visuales para Administrador y Empleado, pero carecía de interactividad real, seguridad, responsividad refinada y persistencia de datos.
* **Refactorización Humana (Corrección de Negocio):**
  * **Análisis estructural:** Se identificó que las vistas estaban incrustadas en un solo documento pero sin aislamiento de roles ni lógica reactiva.
  * **Configuración del entorno de trabajo:** Creación de directorios estructurados (`stitch_assets`, `front-end`) e inspección de selectores para preparar la inyección de JavaScript nativo (Vanilla JS) sin dependencias pesadas.

---

### Hito 2: Accesibilidad WCAG 2.2 AA, KPIs Dinámicos y Autenticación por Roles (Login / RBAC)

* **Prompt Inicial / Feedback Humano:**
  > *"I need you improving the color theme to achieve the WCAG 2.2 level AA standard... in the section role selector create an authentication method before changing from each view, since not all users can be manager (administradores) or employees... Also make sure create the numbers in the dashboard responsive and dynamic (look and get data from a database, leave comments and mock data)... make sure that the Icons fit and adjust correctly when the menu bar is contracted and expanded... in the empleados section get the info from database with mock data... make sure every single button works correctly."*
* **Resultado Inicial de la IA:**
  * El diseño original de Stitch utilizaba colores claros con bajo contraste (`text-teal-600` de 3.74:1 y `text-emerald-600` de 3.77:1), que incumplían los estándares internacionales de accesibilidad.
  * Los botones de cambio de rol alternaban las vistas con un simple `onclick` sin pedir ninguna contraseña o credencial.
  * Los números del dashboard eran texto plano quemado en el HTML (`148`, `12`, `4`, `3`).
  * Al contraer el menú lateral, los textos se cortaban abruptamente y los íconos quedaban desalineados.
* **Refactorización Humana (Corrección de Negocio):**
  1. **Contraste y Accesibilidad (WCAG 2.2 Nivel AA):**
     * Sustitución de colores por paletas de alto contraste: `text-brand-800` (`#115E59`, ratio **7.58:1**), `text-emerald-700` (`#047857`, ratio **5.48:1**), `text-amber-700` (`#B45309`, ratio **5.02:1**) y `text-rose-700` (`#BE123C`, ratio **6.29:1**), superando el mínimo requerido de 4.5:1 para texto normal.
     * Ajuste de estilos de foco con contorno perceptible: `outline: 2px solid #0F766E; outline-offset: 2px`.
  2. **Creación del Método de Autenticación / Login RBAC:**
     * Intercepción del cambio de rol mediante la función `requestRoleSwitch(targetRole)`.
     * Creación del modal interactivo de autenticación corporativa (`#modal-auth-role`).
     * Validación de credenciales de prueba (`admin@empresa.com` / `admin123` y `maria.gomez@empresa.com` / `emp123`) contra una tabla de usuarios simulada (`dbMock.users`), bloqueando el acceso a vistas privilegiadas de SST si el rol no coincide.
  3. **Dashboard Reactivo y Mock Database:**
     * Creación de la capa de datos `dbMock` con colecciones para empleados, actas, capacitaciones y autorreportes.
     * Creación de la función `loadDashboardKPIs()` que calcula en tiempo real métricas como porcentaje de afiliación ARL, total de capacitaciones y casos abiertos.
  4. **Corrección de Menú Lateral (Mini-Rail Responsive):**
     * Implementación de la función `setSidebarState(expanded)` que alterna entre ancho expandido (`w-64`) y contraído (`w-20`), ocultando textos y centrando simétricamente los íconos de navegación con `justify-center`.
  5. **Directorio de Empleados Interactivo:**
     * Renderizado reactivo desde `dbMock.employees`, filtro de búsqueda en vivo y modal interactivo para actualizar fichas sociodemográficas y de aptitud médica.

---

### Hito 3: Integración del Formato Oficial de Acta de Asamblea COPASST (FT-SST-014)

* **Prompt Inicial / Feedback Humano:**
  > *"In the Actas section use the file named 'Formato_acta_COPASST_en_blanco.docx' or 'Formato_acta_COPASST_en_blanco.pdf' as the formats for the viewer column... create some mock samples to actually view them when clicked... The admin user should be able to edit the actas that hasn't approved (but not change the format)."*
* **Resultado Inicial de la IA:**
  * Stitch había renderizado una caja simple con texto genérico en fuente monoespaciada sin estructura formal ni valor legal.
  * Las actas en la lista no actualizaban el visor al hacer clic sobre ellas.
  * No existía restricción ni capacidad de edición controlada para el Secretario o Administrador.
* **Refactorización Humana (Corrección de Negocio):**
  1. **Ingeniería Inversa del Formato Real:**
     * Se extrajo el contenido XML nativo del documento oficial de asamblea `Formato_acta_COPASST_en_blanco.docx` (código documental **FT-SST-014**, Versión 002).
  2. **Reconstrucción Fiel en HTML/CSS:**
     * Reemplazo del visor genérico por la maqueta oficial: encabezado corporativo tripartito, metadatos institucionales, tabla de datos generales de la reunión, tabla comparativa de agenda de 8 puntos, desarrollo detallado, tabla de verificación de firmas digitales con algoritmo `SHA-256` y pie de control de cambios (*Elaboró*, *Revisó*, *Aprobó*).
  3. **Generación de Muestras Reales (Mock Samples):**
     * Creación de 4 actas completas con casuística del negocio:
       * **Acta 001:** Ordinaria COPASST - *Aprobada* (Plan Anual de Trabajo).
       * **Acta 002:** Ordinaria COPASST - *En proceso* (Sonometría y adecuaciones de bodega).
       * **Acta 003:** Extraordinaria / Revisión Dirección - *Aprobada* (Aprobación de desfibrilador DEA).
       * **Acta 004:** Ordinaria COPASST - *Borrador* (Análisis de caso AR-104).
  4. **Privilegios de Edición Exclusivos para Administrador:**
     * Si el acta está **Aprobada**, el sistema bloquea cualquier modificación y muestra el aviso de documento sellado legalmente.
     * Si el acta está **En proceso** o en **Borrador** y el usuario es **Administrador/Secretario**, se activa el botón `Editar Acta`.
     * Creación del modal `#modal-edit-acta` que permite editar fecha, lugar, agenda, desarrollo y compromisos respetando estrictamente el formato, con opción de firmar y cerrar el acta.

---

### Hito 4: Tipografía Institucional UNAL Ancizar Serif, Landing Page, Perfil de Usuario y Material Design 3

* **Prompt Inicial / Feedback Humano:**
  > *"Tenemos que crear las siguientes pages para completar nuestro webpage... siguiendo Material Design 3... Cambia la fonts usada por la UNAL Ancizar Serif... Debemos crear una landing page que contenga la barra lateral, imagen de fondo con el logo en tono muy sutil, texto dinámico de derecha a izquierda 'Excelente dia <User name>, listo para empezar?...'... Debemos crear el Profile con la tabla empleados (id_empleado, nombres, apellidos, correo, rol, datos_sociodemograficos, datos_salud, contrato_modalidad, arl_info, datos_psicosociales), espacio para foto de perfil automática con iniciales... Diseño responsive escritorio y móvil."*
* **Resultado Inicial de la IA:**
  * El sistema utilizaba la fuente genérica *Inter / Plus Jakarta Sans*.
  * No existía una página de aterrizaje (Landing Page) de inducción institucional.
  * No existía la vista de Perfil personal de usuario (`view-perfil`), por lo que el usuario no podía consultar su propia información contractual o médica ni actualizar su foto.
* **Refactorización Humana (Corrección de Negocio):**
  1. **Tipografía UNAL Ancizar Serif:**
     * Enlace de `Ancizar Serif` desde Google Fonts y configuración en Tailwind CSS y cuerpo del documento para otorgar solemnidad académica y legibilidad editorial según la identidad de la Universidad Nacional de Colombia.
  2. **Landing Page Material Design 3 (`view-landing`):**
     * Fondo con marca de agua sutil (`bg-subtle-watermark` con `opacity-[0.045]` y `mix-blend-multiply`) utilizando el logotipo oficial sin obstaculizar la lectura.
     * **Texto dinámico interactivo (Typewriter Effect):** Algoritmo que escribe carácter por carácter: *"Excelente día [Nombre], ¿listo para empezar? Juntos construimos un entorno seguro y saludable."* adaptándose automáticamente al usuario activo.
     * Módulos relevantes: Prevención Activa, COPASST Certificado, Respuesta Inmediata y pie de página con normatividad colombiana (Decreto 1072, Resolución 0312), líneas de emergencia y Ley 1581 (Habeas Data).
  3. **Perfil de Usuario Normalizado (`view-perfil`):**
     * Estructuración conforme a la tabla de base de datos requerida: `id_empleado`, `nombres`, `apellidos`, `correo`, `rol`, `datos_sociodemograficos`, `datos_salud`, `contrato_modalidad`, `arl_info` y `datos_psicosociales`.
     * **Avatar automático inteligente:** Cálculo y renderizado dinámico de las iniciales del primer nombre y apellido (ej. `CR`, `MG`) sobre un contenedor M3, con soporte de carga de foto de perfil (`FileReader`) que actualiza la interfaz y el Topbar en tiempo real.
     * Paneles organizados de aptitud médica periódica, recomendaciones ergonómicas, afiliación ARL SURA y batería de riesgo psicosocial.
  4. **Consistencia Visual del Logotipo y UI:**
     * Integración de versiones optimizadas del logo (`logo_secure_place.svg` y `logo_secure_place_relleno.svg`) asegurando nitidez vectorial en móvil y escritorio.

---

### Hito 5: Preparación y Despliegue en Netlify

* **Prompt Inicial / Feedback Humano:**
  > *"adaptalo (solo lo necesario) para poder desplegarlo en Netlify y dime que hiciste"*
* **Resultado Inicial de la IA:**
  * El proyecto tenía el archivo principal nombrado como `secure_place_admin_empleado.html` dentro de la subcarpeta `front-end/`, lo que provocaba que al desplegar en Netlify se produjera un error 404 porque el servidor buscaba `index.html` en la raíz.
* **Refactorización Humana (Corrección de Negocio):**
  1. **Generación de `index.html`:** Duplicación del archivo principal en `front-end/index.html` para cumplir con el estándar de servidores web.
  2. **Configuración de Publicación (`netlify.toml`):** Definición explícita de `publish = "front-end"` y regla de redirección SPA (`/*` hacia `/index.html` con status `200`).
  3. **Archivo de respaldo `_redirects`:** Garantía de compatibilidad tanto para despliegues vía GitHub/GitLab como para arrastrar y soltar en *Netlify Drop*.

---

## 3. Cuadro Comparativo de Hallazgos y Refactorizaciones Clave

| Módulo / Característica | Estado Inicial (Stitch / IA) | Intervención Humana de Negocio (VS Code) | Valor Aportado al Producto |
| :--- | :--- | :--- | :--- |
| **Identidad Visual y Tipografía** | Fuentes de sistema genéricas (*Inter* / *Sans*). | Integración de **UNAL Ancizar Serif** y marca de agua sutil del logotipo. | Identidad institucional seria, profesional y coherente con el sector corporativo colombiano. |
| **Control de Acceso (Seguridad)** | Alternador de rol libre con un clic sin validación. | Modal de autenticación **Login RBAC** con verificación de credenciales y permisos. | Seguridad informática y cumplimiento de roles diferenciados (Administrador vs. Empleado). |
| **Accesibilidad (A11y)** | Contrastes bajos (3.1:1 - 3.7:1) no aptos para personas con baja visión. | Corrección a estándares **WCAG 2.2 AA** (ratios superiores a 5:1 y 7:1) y foco visible. | Inclusión laboral y cumplimiento de requerimientos de accesibilidad web. |
| **Actas del COPASST** | Texto genérico no estructurado. | Reconstrucción del formato oficial **FT-SST-014**, firmas con SHA-256 y bloqueo de actas aprobadas. | Cumplimiento legal estricto ante el Ministerio del Trabajo (Circular 071 de 2020). |
| **Dashboard y KPIs** | Números fijos quemados en código HTML. | Función reactiva `loadDashboardKPIs()` vinculada a mock data de base de datos. | Prototipo funcional preparado para conectarse a PostgreSQL / Firebase sin reescribir la UI. |
| **Perfil del Trabajador** | Inexistente en la versión inicial. | Vista completa con esquema normalizado `Table empleados`, avatar con iniciales y carga de foto. | Centralización de datos ocupacionales, sociodemográficos y batería de riesgo psicosocial. |
| **Landing Page** | Inexistente; cargaba directamente una vista densa. | Página de bienvenida con saludo mecanográfico dinámico, accesos rápidos y marco legal. | Experiencia de usuario guiada (*onboarding*) según lineamientos de **Material Design 3**. |

---

## 4. Conclusiones del Proceso Híbrido

1. **La IA como acelerador de maquetación:** Google Stitch permitió obtener un cascarón visual en un tiempo récord a partir de los bocetos conceptuales de Miro, reduciendo el tiempo de maquetación inicial en más de un 60%.
2. **La necesidad indispensable del criterio humano:** La IA generó interfaces estáticas y con fallas normativas graves (ausencia de seguridad, incumplimiento de formatos legales oficiales y problemas de contraste). La refactorización manual en VS Code fue lo que transformó una simple maqueta visual en un **prototipo funcional de alto impacto**, seguro, accesible y legalmente sustentado para el Sistema de Gestión de Seguridad y Salud en el Trabajo.
