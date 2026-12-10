# Documento Maestro de Arquitectura e Ingeniería: "Secure Place SG-SST"

## 1. Visión General del Proyecto
**Secure Place** es una plataforma SaaS (Software as a Service) diseñada para la modernización del Sistema de Gestión de Seguridad y Salud en el Trabajo (SG-SST) de la Asamblea Espiritual Nacional de los Bahá’ís de Colombia (AEN). El sistema digitaliza y automatiza procesos críticos: transcripción de actas del COPASST mediante IA, gestión de capacitaciones, autorreporte de condiciones inseguras y registro de incapacidades médicas, asegurando el cumplimiento normativo (Decreto 1072 de 2015, Res. 0312 de 2019) y la protección de datos (Ley 1581 de 2012).

---

## 2. Estrategia de Almacenamiento (Raw Storage & Base de Datos)
Los archivos de audio, sus transcripciones generadas, las actas de las reuniones y las evidencias adjuntas a los reportes (fotos, PDFs de incapacidades) son datos complejos cuyo manejo no es conveniente en una base de datos relacional convencional. Se utiliza **almacenamiento en bruto (raw storage)** empleando formatos de archivo complejos (.wav, .mp3, .txt, .pdf, .json, .png, etc.) en un árbol de directorios diseñado cuidadosamente (ej. bucket S3). 

El acceso a este árbol se garantiza y simplifica indexando las carpetas y sus archivos en una base de datos relacional (PostgreSQL), donde también se describen sus atributos y se relacionan con las entidades del sistema.

### 2.1. Gestión de Grabaciones de Audio
Al grabar una reunión, el archivo de audio se sube al árbol de directorios en bruto y se indexa en la base de datos relacional en la entidad `grabaciones_audio` con los siguientes metadatos:
*   **ID (Nombre del archivo):** Marca de tiempo única del momento de grabación. Formato: `YYYY-MM-DD__HH-MM-SS__CC` (si se repite, se añade un contador incremental).
*   **Timestamp:** Fecha y hora de carga.
*   **Clave Foránea:** Referencia al ID de la reunión del COPASST correspondiente.

### 2.2. Transcripciones Textuales
Un administrador o secretario activa (manual o automáticamente) el servicio de IA para generar transcripciones textuales. El archivo de texto se nombra igual que la grabación original y se indexa en la entidad `transcripciones`:
*   **ID (Nombre del archivo):** Coincide con el audio original.
*   **Timestamp:** Fecha y hora de generación.
*   **Estado:** Pendiente, En revisión, Aprobada.
*   **Claves Foráneas:** Referencia al ID de la reunión COPASST y al ID del administrador/secretario asignado a la revisión.

### 2.3. Generación de Actas
Mediante un LLM, se lee la transcripción y se estructura el acta bajo el formato normativo (ej. FT-SST-014). El archivo final se nombra igual que el audio original y se indexa en la entidad `actas`:
*   **ID (Nombre del archivo):** Coincide con el audio original.
*   **Timestamp:** Fecha y hora de generación.
*   **Estado:** Borrador, En revisión, Aprobada.
*   **Claves Foráneas:** Referencia al ID de la reunión COPASST y al ID del revisor.

### 2.4. Soportes y Evidencias (Autorreportes e Incapacidades)
Los archivos cargados por los empleados (fotos de condiciones inseguras, certificados médicos) se suben al raw storage y se indexan en la entidad `autorreporte`. Se registra la URL segura de la evidencia y se enlaza directamente con el ID del empleado, garantizando confidencialidad médica.

---

## 3. Modelo de Base de Datos Relacional

La base de datos relacional centraliza los flujos de la organización. Las principales entidades son:

*   **`empleados`**: Almacena perfiles, datos sociodemográficos, información de salud, detalles contractuales, afiliación a ARL y batería de riesgo psicosocial.
*   **`autorreporte`**: Registra incidentes, actos inseguros o bajas médicas. Atributos incluyen seguimiento de estado (Abierto, En revisión, Cerrado, Aprobado/Rechazado).
*   **`reunion_copasst`**: 
    *   ID único.
    *   Fecha y hora.
    *   Título (orientado a notificaciones).
    *   Descripción y orden del día.
    *   Estado actual (Programada, Realizada, Cancelada).
*   **`asistencia_reunion`**: Claves foráneas al ID de la reunión y al ID del empleado asistente (verifica quórum).
*   **`capacitacion`** y **`asistencia_capacitacion`**: Entidades análogas para administrar el plan de formación (ej. riesgo mecánico) y registros de participación.
*   **`notificaciones`** y **`notificados`**: Sistema de alertas tempranas sobre riesgos inminentes o capacitaciones.

---

## 4. Arquitectura de Software: Componentes y Conectores

El sistema sigue una arquitectura de tres capas (Three-Tier Architecture), inspirada en patrones de diseño como Spring Boot, dividida en dos grandes bloques de procesamiento.

### 4.1. Flujo Transaccional (General Database)
Ruta lineal que asciende desde la base de datos relacional:
1.  **Model:** Mapeo ORM que representa y proporciona acceso a las entidades relacionales.
2.  **Repository:** Recibe peticiones CRUD y ejecuta operaciones en la base de datos a través del modelo.
3.  **Service:** Implementa la lógica de negocio (RBAC, cálculos de KPIs de dashboard).
4.  **API Gateway:** Recibe peticiones del cliente web, enruta adecuadamente y devuelve respuestas en JSON.

### 4.2. Flujo de Archivos e IA (Reuniones COPASST y Almacenamiento)
Componente generalizado que maneja el raw storage y la orquestación de IA:
1.  **Storage Model:** Mapeo virtual del almacenamiento en bruto.
2.  **Storage Repository:** Peticiones de subida/bajada de archivos mediante streams o firmas URL.
3.  **Storage Service:** Lógica de validación de archivos (pesos máximos, formatos permitidos).
4.  **Transcription Service:** Orquesta la lectura de audio y generación de texto mediante IA externa (ej. Whisper API).
5.  **Act Generation Service:** Utiliza un motor LLM para leer transcripciones y estructurar automáticamente un borrador del acta bajo normatividad. *Requiere firmas y estados de validación humana en la BD.*

---

## 5. Requisitos Funcionales por Rol

### 5.1. Rol: Administrador (Líder SG-SST / RRHH)
1. Crear, acceder, editar y eliminar usuarios en la plataforma.
2. Crear, acceder, editar y eliminar reuniones de capacitación.
3. Registrar el estado de asistencia de empleados en capacitaciones.
4. Crear, acceder, editar y eliminar reuniones del COPASST.
5. Registrar asistencia de empleados a reuniones del COPASST.
6. Gestionar archivos de actas (crear, editar, eliminar) si están en Borrador/Revisión.
7. Subir, acceder y eliminar grabaciones de audio del COPASST.
8. Generar, editar y aprobar transcripciones textuales.
9. Generar, editar y aprobar actas a partir de transcripciones.
10. Consultar, aprobar o rechazar (con justificación obligatoria) autorreportes e incapacidades.
11. Acceder al Dashboard para monitorear ausentismo, riesgos y cumplimiento normativo.

### 5.2. Rol: Secretario (COPASST)
1. Agendar reuniones (ordinarias/extraordinarias), fijando modalidad y orden del día.
2. Cargar archivos de audio crudos recolectados en la sesión.
3. Solicitar al sistema la conversión de audio a texto y resumen ejecutivo.
4. Redactar, corregir y refinar el borrador del acta generado por la IA (validación humana).
5. Gestionar el envío del documento final para capturar firmas de aprobación de la junta.

### 5.3. Rol: Empleado (Operativo / Administrativo)
1. Iniciar sesión segura y visualizar su perfil (datos contractuales, ARL, riesgo psicosocial).
2. Radicar autorreportes (condiciones inseguras, actos, incidentes) adjuntando evidencias.
3. Registrar bajas médicas cargando soportes oficiales de la EPS.
4. Confirmar participación y diligenciar asistencia a capacitaciones.
5. Consultar (solo lectura) las actas vigentes aprobadas por el COPASST.
6. Recibir alertas sobre eventos, capacitaciones o notificaciones de riesgo.

---

## 6. Requisitos No Funcionales (RNF)

*   **Seguridad y Privacidad:** Acceso mediado por validación de roles (RBAC). Tratamiento de información médica y transcripciones bajo estricto apego al Habeas Data (Ley 1581 de 2012).
*   **Trazabilidad y Auditoría:** Toda modificación a documentos formales, incapacidades o actas guarda un rastro inalterable (quién, cómo y cuándo).
*   **Validación Humana de la IA:** El contenido autogenerado por STT y LLMs no tiene validez legal automática; requiere revisión y confirmación explícita.

---

## 7. Stack Tecnológico

Para garantizar independencia tecnológica, control total sobre la privacidad de los datos y evitar costos recurrentes por suscripciones o APIs externas, el stack se fundamenta en el ecosistema Python y herramientas de código abierto autohospedadas (Self-hosted).

*   **Backend:** **FastAPI**. Se elige sobre Flask por su soporte nativo para asincronía (crítico para tareas pesadas como procesar audios e IA), su validación de datos ultrarrápida mediante **Pydantic** y la autogeneración de documentación (Swagger UI). 
*   **Capa de Persistencia y ORM:**
    *   **Base de Datos Relacional:** PostgreSQL.
    *   **ORM & Migraciones:** **SQLAlchemy** para el mapeo objeto-relacional de las entidades (Empleados, Reuniones, Autorreportes) apoyado por **Alembic** para gestionar el control de versiones y migraciones de la base de datos.
    *   **Raw Storage:** Se implementará **MinIO**, un servidor de almacenamiento de objetos 100% compatible con la API de S3 que se puede desplegar localmente. Como alternativa más simple para la etapa inicial, se gestionará el árbol de directorios directamente en el sistema de archivos del servidor (File System local) protegido por los controladores de FastAPI.
*   **Inteligencia Artificial:**
    *   **Speech-to-Text (STT):** En lugar de usar API's de terceros, se utilizará la librería de Python **`faster-whisper`**. Esto permite ejecutar el modelo Whisper localmente en el servidor. Procesa los audios del COPASST sin que la información sensible salga de la infraestructura de la empresa.
    *   **Procesamiento de Actas (LLM):** También se desplegará un modelo de lenguaje Open Source (como **Llama 3 8B** o **Mistral 7B**) utilizando **Ollama** o `llama.cpp` en el servidor. FastAPI se comunicará internamente con este motor enviando la transcripción de Whisper y el *system prompt* normativo para generar el formato del acta.
*   **Seguridad y Autenticación:** Gestión de seguridad nativa en Python implementando **`PyJWT`** para la creación y validación de tokens de sesión (RBAC) y **`passlib`** (con algoritmo Bcrypt) para el cifrado seguro de contraseñas.
*   **Frontend (Cliente Web):**
---

## 8. Ciclo de Vida del Software (CI/CD y Testing)

*   **Ramas y GitFlow:** 
    *   `main` (Producción), `develop` (Staging/QA), y `feature/*` (Desarrollo).
    *   No se aceptan fusiones (merges) sin un Pull Request aprobado y con pruebas exitosas.
*   **Testing:**
    *   *Unitario:* Pruebas a la lógica de negocio pura (servicios de cálculo de quórum, validación de formatos de archivo).
    *   *Integración:* Pruebas de los endpoints RESTful interactuando con la base de datos de prueba.
    *   *E2E (End-to-End):* Flujos completos automatizados simulando interacciones del usuario en el navegador.
*   **Pipeline CI/CD:**
    *   Validación de código (Linters), ejecución de pruebas, construcción de imágenes Docker y despliegue automatizado a la nube elegida.

---

## 9. Especificación de Endpoints Críticos (API REST)

| Método | Ruta | Servicio y Propósito | Nivel de Acceso |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/login` | Autentica credenciales y retorna token JWT. | Público |
| `POST` | `/api/v1/reuniones` | Crea y agenda una nueva reunión del COPASST. | Admin, Secretario |
| `POST` | `/api/v1/reuniones/:id/audio` | Sube audio a Raw Storage, crea indexación y dispara IA. | Admin, Secretario |
| `PATCH` | `/api/v1/actas/:id` | Modifica y guarda el borrador del acta autogenerado. | Admin, Secretario |
| `POST` | `/api/v1/actas/:id/aprobar` | Cambia estado a Aprobada, registra auditoría y firma. | Admin, Secretario |
| `POST` | `/api/v1/autorreportes` | Recibe FormData con incidentes/incapacidades y evidencias. | Empleado, Todos |
| `GET` | `/api/v1/dashboard/metricas` | Calcula ausentismo y estado de autorreportes. | Admin |