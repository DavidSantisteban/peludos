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

## 🚀 Quick Start

### Requisitos Previos
- Docker y Docker Compose
- Python 3.8+
- Node.js (para frontend)

### Instalación con Docker Compose

1. **Clonar el repositorio**
```bash
git clone <url-repositorio>
cd peludos
```

2. **Configurar variables de entorno**
```bash
cd pet-care-backend
cp .env.example .env
# Edita .env con tus configuraciones
```

3. **Levantar los servicios**
```bash
docker-compose up -d
```

La API estará disponible en: `http://localhost:8000`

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
│   ├── scripts/               # Scripts útiles
│   ├── tests/                 # Tests unitarios
│   ├── requirements.txt       # Dependencias Python
│   ├── Dockerfile            # Configuración Docker
│   └── docker-compose.yml    # Orquestación de contenedores
├── pet-care-frontend/
│   └── ...                    # Aplicación frontend
├── docs/
│   ├── erd.dbml              # Diagrama entidad-relación
│   └── erd.dbdiagram         # ERD en formato DBDiagram
└── postman/                   # Colección Postman para testing
```

## 🗄️ Modelos de Datos

La aplicación incluye los siguientes modelos principales:

- **Usuarios**: Dueños de mascotas y profesionales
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

Ejecutar los tests del backend:

```bash
cd pet-care-backend
pytest
```

Para ejecutar tests específicos:
```bash
pytest tests/test_usuarios_rol.py -v
```

Para generar cobertura:
```bash
pytest --cov=app tests/
```

## 📝 Variables de Entorno

Crea un archivo `.env` en `pet-care-backend/` con las siguientes variables:

```env
# Base de datos
DATABASE_URL=postgresql://peludos_user:peludos_pass@db:5432/peludos_db

# JWT
SECRET_KEY=tu-clave-secreta-super-segura
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Email (opcional)
MAIL_USERNAME=tu-email@example.com
MAIL_PASSWORD=tu-contraseña
MAIL_FROM=noreply@peludos.com

# Configuración de la API
DEBUG=False
ENVIRONMENT=development
```

## 🔐 Autenticación

La API utiliza autenticación JWT. Para obtener un token:

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"usuario","password":"contraseña"}'
```

Usa el token en subsecuentes requests:

```bash
curl -X GET "http://localhost:8000/api/usuarios/me" \
  -H "Authorization: Bearer <tu-token>"
```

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
docker-compose restart db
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

## 📦 Postman

Se incluye una colección de Postman para testing de endpoints. Importa los archivos en `/postman/`:

- `PeludOS.postman_collection.json`
- `PeludOS.postman_environment.json`

Luego configura el environment con tus valores locales.

## 📋 Diagramas

- **ERD (Entity-Relationship Diagram)**: Consulta `/docs/erd.dbml` para ver la estructura de la base de datos
- Visualiza en: https://dbdiagram.io/

## 🤝 Contribución

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 📞 Contacto

Para reportar bugs o sugerencias, abre un issue en el repositorio.

---

**Nota**: Este es un proyecto académico de la Programación Web. Desarrollado como parte del curso de Programación Web.
