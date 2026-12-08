# Instalación y Despliegue con Docker

Guía para levantar el entorno de TaskFlow API desde cero.

## Requisitos

- Docker Desktop instalado y corriendo
- Python instalado
- PowerShell

## Pasos

### 0. Generar clave secreta

Ubícate en la carpeta del proyecto y genera una clave:

```powershell
cd RUTA_DEL_PROYECTO\TaskFlowWeb
$secret = python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Reemplaza `RUTA_DEL_PROYECTO` por la ruta donde alojaste la descarga del proyecto, por ejemplo `D:\Compartido\U_Andes`.

### 1. Detener y eliminar el contenedor anterior

```powershell
docker stop taskflow-api
docker rm taskflow-api
```

Si no existe, puede generar error pero se puede ignorar.

### 2. Eliminar el volumen (opcional)

```powershell
docker volume rm taskflow-db
```

Esto borra la base de datos. Solo si se desea empezar en limpio.

### 3. Construir la imagen

```powershell
docker rmi taskflow-api:1.0
docker build -t taskflow-api:1.0 .
```

La primera vez puede tardar unos minutos.

### 4. Ejecutar el contenedor

```powershell
docker run -d `
  --name taskflow-api `
  --restart unless-stopped `
  -p 8000:8000 `
  -e SQLITE_PATH=/app/data/db.sqlite3 `
  -e "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,*" `
  -e DJANGO_SECRET_KEY="$secret" `
  -v taskflow-db:/app/data `
  taskflow-api:1.0
```

### 5. Crear usuario de la API

```powershell
docker exec taskflow-api python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('postman-test', 'test@acmecorp.com', 'TU_CONTRASENA')"
```

Cambia `TU_CONTRASENA` por una contraseña real.

### 6. Verificar

```powershell
docker ps --filter "name=taskflow-api"
docker logs taskflow-api
```

Debe aparecer el estado `Up` y en los logs debe decir que Gunicorn está escuchando.

## URLs

- TaskFlow: http://localhost:8000/
- API: http://localhost:8000/api/
- Swagger: http://localhost:8000/api/docs/
- Admin: http://localhost:8000/admin/ (usuario: postman-test)

## Problemas comunes

**"DJANGO_SECRET_KEY must be set"**
No generaste la clave o cambiaste de terminal. Vuelve al paso 0.

**"NOT NULL constraint failed: sprint_id"**
El volumen tiene datos viejos. Elimínalo (paso 2) y repite desde el paso 4.

**"volume is in use"**
Hay otro contenedor usándolo. Elimínalo primero con `docker rm -f nombre` y luego borra el volumen.

**"port is already allocated"**
Algo ya usa el puerto 8000. Ciérralo o cambia el puerto en el docker run.