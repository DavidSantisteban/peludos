# PeludOS 🐾

Una plataforma integral de cuidado de mascotas que conecta a dueños de mascotas con veterinarios, profesionales del cuidado y servicios especializados.

## 📋 Descripción

PeludOS es una aplicación web completa diseñada para facilitar el cuidado y bienestar de las mascotas. Permite a los usuarios:

- 🏥 Agendar citas veterinarias
- 💊 Gestionar medicamentos y vacunas
- 🛒 Comprar productos para mascotas
- 💬 Comunicarse con profesionales
- ⭐ Dejar reseñas de servicios
- 📝 Gestionar recordatorios de cuidados
- 👤 Administrar perfiles de mascotas

## 🏗️ Arquitectura

El proyecto está dividido en dos componentes principales:

### Backend
- **Framework**: FastAPI
- **Base de datos**: PostgreSQL
- **ORM**: SQLAlchemy
- **Autenticación**: JWT con Passlib
- **Ubicación**: `/pet-care-backend`

### Frontend
- **Ubicación**: `/pet-care-frontend`

## 👥 Roles y portales

PeludOS separa la **infraestructura** de la **operación de cada clínica**. Cuatro roles, cada uno con su portal en el front:

| Rol | Portal | Qué puede |
| --- | --- | --- |
| Cliente | `/` (tienda, mascotas, citas) | Comprar en la tienda de cada clínica, agendar citas, chatear con el profesional de su cita, confirmar la recepción de sus pedidos y cancelarlos antes de que la clínica los prepare. |
| Profesional | `/profesional` | Su consultorio: sus citas asignadas (confirmar, completar, cancelar) y el despacho de los pedidos de **su** veterinaria hasta `enviado`. |
| Gestor | `/gestor` | La recepción de **su** clínica: agenda completa del equipo (con reprogramar y reasignar profesional), contratar y desactivar personal, crear sus cuentas de login, publicar el catálogo de la tienda de su clínica y despachar pedidos (hasta `enviado`). |
| Administrador | `/admin` | Solo infraestructura: usuarios y roles, veterinarias, fichas y cuentas de los gestores, y supervisión global de pedidos (solo lectura). **No** gestiona personal, catálogos ni estados de pedidos: eso es de cada clínica. |

El `id_veterinaria` de cada operación sale de la ficha del que pide: un gestor no puede crear personal en otra clínica (400), ni tocar fichas o productos ajenos (404). La entrega de un pedido la confirma el cliente que lo recibió; la clínica no cierra el ciclo.

## 🚀 Quick Start

### Requisitos Previos
- Docker y Docker Compose
- Python 3.11+ (la versión que usa el contenedor de la API)
- Node.js (para frontend)

### Instalación con Docker Compose

1. **Clonar el repositorio**
```bash
git clone <url-repositorio>
cd peludos
```

2. **Configurar variables de entorno**

El `.env.example` ya viene alineado con los valores por defecto de `docker-compose.yml` (solo tenés que cambiar `SECRET_KEY` antes de nada en serio):

```bash
cd pet-care-backend
cp .env.example .env
```

3. **Levantar los servicios**

```bash
docker compose up -d
```

La API estará disponible en: `http://localhost:8000`

4. **Crear las tablas de la base de datos** (una DB recién creada no tiene tablas: sin este paso, `POST /auth/register` responde 500)

```bash
docker compose exec -T api alembic upgrade head
```

5. **(Opcional) Crear el primer administrador**

El registro público solo crea clientes y los endpoints de administración exigen ser admin, así que el bootstrap del primer admin es un script:

```bash
docker compose exec -T -e PYTHONPATH=/app api \
  python scripts/create_admin.py --correo admin@peludos.com --contrasena "cambia-esto"
```

Si el correo ya existe, el usuario se promueve a administrador (no cambia la contraseña).

### Instalación Manual (Desarrollo)

#### Backend

1. **Crear entorno virtual**
```bash
cd pet-care-backend
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

2. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

3. **Configurar base de datos**
```bash
# Asegúrate de que PostgreSQL está corriendo en localhost:5432
alembic upgrade head
```

4. **Crear usuario administrador (opcional)**
```bash
python scripts/create_admin.py
```

5. **Ejecutar servidor de desarrollo**
```bash
uvicorn app.main:app --reload
```

La API estará disponible en: `http://localhost:8000`

#### Frontend

```bash
cd pet-care-frontend
npm install
npm start
```

### 🌱 Datos de demostración

Para cargar un mundo limpio y presentable (borra todos los datos actuales de la base y siembra 2 veterinarias con su personal, productos, un cliente con mascotas e historial de salud, citas para hoy y para los próximos días, y pedidos en los 4 estados del ciclo de despacho):

```bash
cd pet-care-backend
docker compose exec -T -e PYTHONPATH=/app api python scripts/demo_seed.py --confirmar
```

⚠️ Acción destructiva: pide `--confirmar` para ejecutar; sin la flag solo muestra el plan (dry-run).

Cuentas que quedan listas para la demo:

| Rol | Correo | Contraseña |
| --- | --- | --- |
| Administrador | `admin.f1@peludos.com` | `Admin1234` |
| Gestor (Vet Central) | `gestor.f1@peludos.com` | `GestorPass1` |
| Profesional (Vet Central) | `vet.ana@peludos.com` | `VetPass123` |
| Profesional (Vet Central) | `vet.elena@peludos.com` | `VetPass123` |
| Profesional (Clínica Rincón) | `vet.diego@peludos.com` | `VetPass123` |
| Cliente | `demo@peludos.com` | `Cliente123` |

Guion de demo rápido con esas cuentas:

1. **Rocío** (`/gestor`): la agenda de Vet Central arranca con una cita de hoy, reprograma o reasigna la cita de Elena, confirma el pedido pendiente y lo procesa hasta `enviado`.
2. **Ana** (`/profesional`): ve sus citas y despacha un pedido de su veterinaria.
3. **Cliente demo** (`demo@peludos.com`): confirma la recepción del pedido enviado y deja la reseña del entregado.
4. **Admin** (`/admin`): usuarios y roles, veterinarias, gestores, y el listado global de pedidos en solo lectura.

## 📚 Documentación de la API

Una vez que el servidor está corriendo, accede a:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🏛️ Estructura del Proyecto

```
peludos/
├── pet-care-backend/
│   ├── app/
│   │   ├── core/              # Configuración de seguridad
│   │   ├── models/            # Modelos SQLAlchemy
│   │   ├── schemas/           # Esquemas Pydantic
│   │   ├── routers/           # Endpoints de la API
│   │   ├── crud/              # Operaciones CRUD
│   │   ├── main.py           # Punto de entrada
│   │   ├── config.py         # Configuración
│   │   └── database.py       # Conexión DB
│   ├── alembic/               # Migraciones de base de datos
│   ├── postman/               # Colección + environment + README de uso
│   ├── docs/                  # Esquema de datos (DBML del ER)
│   ├── scripts/               # Scripts útiles (create_admin.py, demo_seed.py)
│   ├── tests/                 # Tests (pytest + TestClient)
│   ├── requirements.txt       # Dependencias Python
│   ├── Dockerfile             # Configuración Docker
│   └── docker-compose.yml     # Orquestación de contenedores
├── pet-care-frontend/
│   └── ...                    # Aplicación frontend
└── .github/workflows/         # CI (pytest + humo de Postman/Newman)
```

## 🗄️ Modelos de Datos

La aplicación incluye los siguientes modelos principales:

- **Usuarios**: Dueños de mascotas y profesionales
- **Gestores de veterinaria**: El encargado que opera cada clínica (ficha + cuenta)
- **Mascotas**: Información de las mascotas
- **Veterinarias**: Clínicas veterinarias registradas
- **Profesionales**: Veterinarios y especialistas
- **Citas Veterinarias**: Agendamiento de citas
- **Medicamentos**: Inventario de medicinas
- **Vacunas**: Registro de vacunaciones
- **Productos**: Catálogo de productos
- **Pedidos**: Compras realizadas
- **Carritos**: Carrito de compra
- **Recordatorios**: Recordatorios de cuidados
- **Reseñas**: Opiniones de servicios
- **Mensajes**: Sistema de comunicación

## 🧪 Testing

La suite corre en Docker (la herramienta verificadora de este repo):

```bash
cd pet-care-backend
docker compose exec -T api python -m pytest -q          # suite completa
docker compose exec -T api python -m pytest -q tests/test_mascotas.py   # modulo a modulo
```

El frontend corre la suya con vitest (a través del builder de Angular):

```bash
cd pet-care-frontend
npx ng test --watch=false                    # suite completa
npx ng test --watch=false --include='**/cita-nueva.spec.ts'   # archivo por archivo
```

El build del front (`npx ng build`) es el chequeo de tipos de TypeScript de toda la app.

## 📝 Variables de Entorno

Crea un archivo `.env` en `pet-care-backend/` (hay un `.env.example` como base). Estas son las que la aplicación realmente lee (`app/config.py`):

```env
# Base de datos (los POSTGRES_* los usa docker-compose)
POSTGRES_USER=peludos_user
POSTGRES_PASSWORD=peludos_pass
POSTGRES_DB=peludos_db
POSTGRES_HOST=db
POSTGRES_PORT=5432
DATABASE_URL=postgresql://peludos_user:peludos_pass@db:5432/peludos_db

# JWT
SECRET_KEY=cambia-esta-clave
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# CORS: origenes del frontend Angular, separados por coma
BACKEND_CORS_ORIGINS=http://localhost:4200,http://127.0.0.1:4200
```

## 🔐 Autenticación

La API utiliza autenticación JWT. El login usa form-data (OAuth2), no JSON:

```bash
curl -X POST "http://localhost:8000/auth/login" \
  -d "username=usuario@example.com" \
  -d "password=contraseña"
```

Usa el token en subsecuentes requests:

```bash
curl -X GET "http://localhost:8000/usuarios/me" \
  -H "Authorization: Bearer <tu-token>"
```

Roles: `cliente`, `profesional`, `gestor` y `administrador` (ver [Roles y portales](#-roles-y-portales)). El rol `profesional` solo se asigna al crear la cuenta de una ficha (`POST /profesionales/{id}/cuenta`, gestor de la clínica) y el rol `gestor` al crear la cuenta de su ficha (`POST /gestores-veterinaria/{id}/cuenta`, admin); nunca cambiándolos a mano.

## 🛠️ Desarrollo

### Agregar una nueva migración

```bash
cd pet-care-backend
alembic revision --autogenerate -m "Descripción del cambio"
alembic upgrade head
```

### Crear un nuevo router

1. Crear el archivo en `app/routers/`
2. Crear modelos en `app/models/`
3. Crear schemas en `app/schemas/`
4. Crear operaciones CRUD en `app/crud/`
5. Incluir el router en `app/main.py`

## 🐛 Troubleshooting

### Error de conexión a base de datos
```bash
# Asegúrate de que PostgreSQL está corriendo
# O reinicia Docker Compose
docker compose restart db
```

### Puerto ya en uso
```bash
# Cambia el puerto en docker-compose.yml
# O libera el puerto:
lsof -i :8000  # Identifica el proceso
kill -9 <PID>  # Termina el proceso
```

### Migraciones fallidas
```bash
# Resetea la base de datos (en desarrollo)
alembic downgrade base
alembic upgrade head
```

## 📦 Postman / Newman

La colección de humo vive en `pet-care-backend/postman/` (colección + environment + instrucciones en su README). Verifica el flujo real contra el stack de Docker y se corre también en el CI:

```bash
cd pet-care-backend
newman run postman/peludos.postman_collection.json \
  -e postman/environment.local.json \
  --folder "Smoke cliente (DB vacia)"
```

Para el flujo admin, primero promové a un usuario (la receta completa está en `pet-care-backend/postman/README.md`).

## 📋 Diagramas

- **ERD (Entity-Relationship Diagram)**: `pet-care-backend/docs/erd.dbml`, generado por introspección de los modelos SQLAlchemy. Visualiza en https://dbdiagram.io/
- **Formato DBDiagram**: `pet-care-backend/docs/erd.dbdiagram`

## 🤝 Contribución

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Proyecto académico de la asignatura Programación Web. Uso libre dentro del curso.

## 📞 Contacto

Para reportar bugs o sugerencias, abre un issue en el repositorio.

---

**Nota**: Este es un proyecto académico de la Programación Web. Desarrollado como parte del curso de Programación Web.
