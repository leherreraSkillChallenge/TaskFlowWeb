# TaskFlowWeb

Sistema de gestión de proyectos, sprints y tareas con **API REST** (Django REST Framework) y **frontend web** construido sobre Django.

## Características

- Gestión jerárquica: **Proyectos → Sprints → Tareas**
- API REST con filtros, búsqueda, ordenamiento y paginación
- Documentación interactiva con Swagger (drf-spectacular)
- Frontend web con dashboards y formularios
- Validaciones de negocio (fechas coherentes, sincronización estado/completada)
- Protección de integridad referencial (borrados con conflicto 409)
- Despliegue con Docker + Gunicorn + Whitenoise
- Suite de 49 tests automatizados con CI (GitHub Actions)
- Health-check en `/api/health/` con verificación de base de datos y migraciones
- Logging de aplicación por stdout (visible en `docker logs`)

## Tecnologías

- Python 3.13 / Django 6.1
- Django REST Framework 3.18
- django-filter, django-cors-headers
- drf-spectacular (OpenAPI / Swagger)
- SQLite (desarrollo)
- Docker + Gunicorn + Whitenoise

## Instalación local

```bash
# 1. Clonar el repositorio
git clone https://github.com/leherreraSkillChallenge/TaskFlowWeb.git
cd TaskFlowWeb

# 2. Crear y activar el entorno virtual
python -m venv env
env\Scripts\activate        # Windows
# source env/bin/activate   # Linux/macOS

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
copy .env.example .env      # Windows
# cp .env.example .env      # Linux/macOS
# Edita .env con tus valores

# 5. Aplicar migraciones
python manage.py migrate

# 6. Ejecutar el servidor
python manage.py runserver
```

La aplicación queda en `http://127.0.0.1:8000/` y la documentación de la API en `http://127.0.0.1:8000/api/docs/`.

## Ejecutar los tests

```bash
python manage.py test
```

## Despliegue con Docker

Ver [DOCKER.md](DOCKER.md) para instrucciones detalladas.

```bash
docker build -t taskflowweb .
docker run -p 8000:8000 --env-file .env.docker taskflowweb
```

## Documentación de la API

- Colección de Postman: [Postman_TaskFlow_API.postman_collection.json](Postman_TaskFlow_API.postman_collection.json)
- Guía de uso: [USO_API_POSTMAN.md](USO_API_POSTMAN.md)
- Swagger UI: `/api/docs/`
- Esquema OpenAPI: `/api/schema/`

## Estructura del proyecto

```
TaskFlowWeb/
├── api/                  # Aplicación principal (modelos, API, frontend, tests)
│   ├── management/       # Comandos personalizados (ensure_api_user)
│   ├── migrations/
│   ├── static/api/       # CSS/JS del frontend
│   └── templates/api/    # Plantillas del frontend
├── taskflow/             # Configuración del proyecto Django
├── Dockerfile
├── requirements.txt
└── manage.py
```

## Licencia

Uso educativo / Skill Challenge.