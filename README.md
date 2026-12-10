# Secure Place SG-SST

Sistema de gestión de seguridad y salud en el trabajo.
Centraliza fichas de empleados, reuniones COPASST, capacitaciones,
autorreportes, incapacidades y generación de actas asistida por IA.

## Tecnologías

| Tecnología | Propósito |
|---|---|
| React y Vite | Interfaz web |
| Python y FastAPI | API REST y lógica de negocio |
| Pydantic | Validación de datos |
| SQLAlchemy | Persistencia de entidades |
| PostgreSQL 16 | Base de datos relacional |
| Alembic | Migraciones de base de datos |
| Docker y Docker Compose | Despliegue de servicios |
| JWT y Argon2 | Autenticación |
| RBAC | Control de acceso por roles |
| Faster-Whisper | Transcripción local de audio |
| Mistral 7B y llama.cpp | Generación local de resúmenes y actas |
| Ed25519 | Firma criptográfica de actas |
| Pytest | Pruebas automatizadas del backend |

## Arquitectura C&C

Monolito modular con servicios de persistencia e inferencia
independientes.

```mermaid
flowchart TB
    U[Usuario]
    F[Frontend React / Vite]

    subgraph API[Backend FastAPI]
        A[Identidad y autorización]
        E[Empleados]
        R[Reuniones COPASST]
        C[Capacitaciones]
        P[Autorreportes e incapacidades]
        D[Dashboard y notificaciones]
        M[Gestión de actas]
        W[Faster-Whisper]
        S[Firmas Ed25519]

        R --> M
        M --> W
        M --> S
    end

    DB[(PostgreSQL 16)]
    FS[(Almacenamiento privado)]
    L[llama.cpp / Mistral 7B]

    U -->|HTTP| F
    F -->|REST / JSON / JWT| API
    API -->|SQL / TCP| DB
    API -->|Sistema de archivos| FS
    M -->|HTTP / JSON| L
```

## Instalación

### Requisitos

- Docker y Docker Compose.
- Node.js 22.12 o superior y npm.
- OpenSSL.
- Modelo compatible con Faster-Whisper.
- Mistral 7B Instruct v0.3 GGUF y llama.cpp.

### Configuración inicial

Desde la raíz del proyecto:

```bash
cd backend
cp -n .env.example .env
mkdir -p secrets models
chmod 700 secrets
```

En una instalación nueva, generar los secretos:

```bash
umask 077
openssl rand -base64 32 > secrets/data-keys
openssl rand -hex 48 > secrets/jwt
openssl rand -hex 32 > secrets/postgres-owner-password

OWNER_PASSWORD=$(cat secrets/postgres-owner-password)
RUNTIME_PASSWORD=$(openssl rand -hex 32)

printf '%s\n' \
"postgresql+psycopg://secure_place:$OWNER_PASSWORD@database:5432/secure_place" \
> secrets/migration-url

printf '%s\n' \
"postgresql+psycopg://secure_place_api:$RUNTIME_PASSWORD@database:5432/secure_place" \
> secrets/runtime-database-url

unset OWNER_PASSWORD RUNTIME_PASSWORD
```

Configurar permisos de lectura de los secretos para sus respectivos
contenedores. La API utiliza UID/GID 10001.
En Fedora, verificar las etiquetas SELinux de los montajes.

No regenerar secretos sobre una instalación existente.

### Modelos locales

Ubicar el modelo de Faster-Whisper en:

    backend/models/whisper/

Iniciar llama.cpp con el modelo Mistral:

```bash
llama-server -m /ruta/modelo.gguf \
  --alias mistral-7b-instruct \
  --host 0.0.0.0 --port 8080 \
  --ctx-size 8192
```

Restringir el acceso al motor mediante el firewall.
Configurar LLM_ENDPOINT en backend/.env con una dirección
privada alcanzable desde el contenedor API.

### Backend

Para una instalación nueva:

```bash
docker volume create backend_postgres_data
docker compose config --quiet
docker compose build api
docker compose up -d database
```

Esperar a que PostgreSQL esté disponible y ejecutar:

```bash
docker compose run --rm --no-deps \
  -v "$PWD/secrets/migration-url:/run/migration-url:ro" api \
  sh -ec 'export AUTH_DATABASE_URL="$(cat /run/migration-url)"; exec alembic upgrade head'

docker compose exec -T database \
  psql -U secure_place -d secure_place < scripts/grant-runtime.sql

docker compose exec database \
  psql -U secure_place -d secure_place
```

Dentro de PostgreSQL:

```sql
\password secure_place_api
\q
```

Asignar la misma contraseña configurada en runtime-database-url.

Iniciar la API y crear el administrador inicial:

```bash
docker compose up -d api

docker compose exec api python -m app.cli create-admin \
  --email admin@example.org \
  --name 'Administrador SG-SST'

curl --fail http://127.0.0.1:8000/health
```

Para levantamientos posteriores:

```bash
docker compose up -d
```

### Frontend

Desde la raíz del proyecto:

```bash
cd frontend/front-end-react
npm ci
cp -n .env.example .env.local
API_PROXY_TARGET=http://127.0.0.1:8000 npm run dev
```

Acceder a http://127.0.0.1:5173.

Para compilar y ejecutar:

```bash
npm run build
API_PROXY_TARGET=http://127.0.0.1:8000 npm run preview -- --port 5173
```

## Uso y pruebas funcionales

| Rol | Operaciones |
|---|---|
| Administrador | Consultar indicadores, gestionar fichas, reuniones, capacitaciones, revisar reportes y descargar actas formalizadas. |
| Secretario | Gestionar reuniones, asistencia, transcripciones, resúmenes y actas. |
| Miembro COPASST | Consultar reuniones, confirmar participación, consultar y firmar actas según autorización. |
| Empleado | Consultar su ficha, participar en capacitaciones y radicar autorreportes e incapacidades. |

### Escenarios de prueba

1. Iniciar sesión y verificar los permisos de cada rol.
2. Consultar y editar una ficha de empleado.
3. Crear una reunión, registrar asistencia y verificar el quórum.
4. Cargar audio, transcribir, revisar y aprobar el resumen.
5. Generar, revisar, firmar y formalizar un acta.
6. Crear una capacitación y registrar asistencia.
7. Radicar un autorreporte como empleado y revisarlo como administrador.
8. Verificar indicadores, calendario y notificaciones.

## Pruebas automatizadas

Backend, utilizando PostgreSQL temporal aislado:

```bash
cd backend
bash scripts/verify-mvp.sh
```

Frontend:

```bash
cd frontend/front-end-react
npm run build
npm run test:integracion
```

La prueba de integración requiere una base de ensayo preparada,
Chromium y las variables CHROME_BIN, E2E_BASE_URL y
E2E_CREDENTIALS_FILE.

## Demostración local

La instancia de demostración utiliza:

- Frontend: http://127.0.0.1:5173
- Backend: http://127.0.0.1:8017
- Cuatro cuentas de ensayo facilitadas por separado.

Comprobar disponibilidad:

```bash
docker ps --filter name=secure-place-entrega
curl -fsS http://127.0.0.1:8017/health
systemctl --user status secure-place-entrega-web --no-pager
```

Si únicamente falla el frontend:

```bash
systemctl --user restart secure-place-entrega-web
```

La base de demostración es temporal. No detener sus contenedores
ni reiniciar el equipo durante la presentación.

El despliegue convencional utiliza PostgreSQL persistente.
