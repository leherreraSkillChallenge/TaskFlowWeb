# Docker - TaskFlow API

Este contenedor publica la API Django REST Framework.

## Exposicion actual de puertos

La configuracion desplegada actualmente usa estas rutas:

- Puerto interno del contenedor: `8000`
- Puerto externo del equipo anfitrion: `8000`
- Escucha de Gunicorn dentro del contenedor: `0.0.0.0:8000`
- Mapeo creado: `0.0.0.0:8000 -> 8000/tcp`
- Nombre del contenedor: `taskflow-api`
- Nombre de la imagen: `taskflow-api:1.0`
- Volumen de persistencia: `taskflow-db`
- Ruta SQLite dentro del contenedor: `/app/data/db.sqlite3`

`EXPOSE 8000` del Dockerfile documenta el puerto interno, pero no publica el puerto.
Para exponerlo al equipo anfitrion se debe usar `-p 8000:8000` al crear el contenedor:

```text
puerto anfitrion : puerto contenedor
8000             : 8000
```

La configuracion actual se creo con:

```powershell
docker run -d `
  --name taskflow-api `
  --restart unless-stopped `
  -p 8000:8000 `
  -e SQLITE_PATH=/app/data/db.sqlite3 `
  -e "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,*" `
  -v taskflow-db:/app/data `
  taskflow-api:1.0
```

Acceso desde el equipo anfitrion:

- API: http://localhost:8000/api/tareas/
- Personas: http://localhost:8000/api/personas/
- Swagger: http://localhost:8000/api/docs/
- Admin: http://localhost:8000/admin/

Acceso desde otro equipo de la red local:

```text
http://IP_DEL_ANFITRION:8000/
```

Para consultar la IP del equipo Windows:

```powershell
ipconfig
```

El puerto 8000 debe estar permitido en el Firewall de Windows si se habilita el acceso desde otros equipos.

### Verificar el mapeo

```powershell
docker ps --filter "name=taskflow-api"
docker port taskflow-api
curl.exe -i http://127.0.0.1:8000/
```

La columna `PORTS` debe mostrar:

```text
0.0.0.0:8000->8000/tcp
```

## Requisitos

- Docker Desktop iniciado
- PowerShell
- Una clave secreta para Django

## Generar DJANGO_SECRET_KEY

`DJANGO_SECRET_KEY` no debe ser el texto de ejemplo `cambia-esta-clave-en-produccion`.
Debes generar una clave aleatoria y mantenerla protegida.

### Generar la clave con Python

Desde PowerShell:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Ejemplo de resultado:

```text
FrZ8xK7mP2nV9qL4tR6wY1cH5jS8dA3bN0kU7eG2iM
```

No uses el ejemplo anterior. Guarda el valor generado en una ubicación segura.

### Generar la clave con Django

Desde la carpeta del proyecto:

```powershell
cd "D:\Compartido\U_Andes\TaskFlowWeb"
.\env\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

El resultado es una clave válida para `SECRET_KEY`.

### Usar la clave en el contenedor

Después de generar la clave, reemplaza el texto de ejemplo:

```powershell
-e DJANGO_SECRET_KEY="CLAVE_GENERADA"
```

Ejemplo completo:

```powershell
docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="CLAVE_GENERADA" `
  -e SQLITE_PATH=/app/data/db.sqlite3 `
  -v taskflow-data:/app/data `
  taskflow-api:1.0
```

Puedes generar la clave y conservarla en una variable de PowerShell:

```powershell
$secret = python -c "import secrets; print(secrets.token_urlsafe(50))"

docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="$secret" `
  -e SQLITE_PATH=/app/data/db.sqlite3 `
  -v taskflow-data:/app/data `
  taskflow-api:1.0
```

### Buenas practicas

- No escribas la clave real directamente en el `Dockerfile`.
- No la publiques en GitHub, Docker Hub o capturas.
- No la guardes en `Postman`.
- No uses la misma clave entre diferentes ambientes si debes separarlos.
- Usa la misma clave en el reinicio del mismo contenedor si quieres conservar sesiones válidas.
- En producción, utiliza secretos de Docker, variables de entorno del servidor o un gestor de secretos.

## Crear el usuario de la API al iniciar

El arranque del contenedor ejecuta `ensure_api_user` después de aplicar las
migraciones. Si se configuran `DJANGO_API_USERNAME` y `DJANGO_API_PASSWORD`,
crea un usuario normal para la API cuando aún no exista. Si ya existe, lo deja
sin cambios; no restablece su contraseña en cada reinicio. Si no se configuran
ambas variables, no crea ningún usuario.

Guarda la configuración localmente en `.env.docker` (no la agregues a Git):

```text
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_SECRET_KEY=REEMPLAZA_CON_UNA_CLAVE_ALEATORIA
SQLITE_PATH=/app/data/db.sqlite3
DJANGO_API_USERNAME=postman-test
DJANGO_API_PASSWORD=REEMPLAZA_CON_UNA_CLAVE
```

`.env.docker` está excluido tanto del contexto de construcción como de Git.
Docker lee el archivo en la máquina anfitriona y pasa las variables al iniciar
el contenedor:

Construye la imagen y reemplaza el contenedor existente. El volumen se conserva:

```powershell
$docker = 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
& $docker build -t taskflow-api:local .
& $docker stop taskflow-api-local
& $docker rm taskflow-api-local
& $docker volume create taskflow-data

& $docker run -d `
  --name taskflow-api-local `
  --restart unless-stopped `
  -p 8000:8000 `
  --env-file .env.docker `
  -v taskflow-data:/app/data `
  taskflow-api:local
```

El usuario se crea en la base de datos del volumen, no en la imagen. Si el
volumen ya contiene `postman-test`, el comando conserva esa cuenta y contraseña.
Para cambiarla, usa `python manage.py changepassword postman-test` dentro del
contenedor.

## Construir la imagen

Desde la carpeta del proyecto:

```powershell
cd "D:\Compartido\U_Andes\TaskFlowWeb"
docker build -t taskflow-api:1.0 .
```

## Ejecutar el contenedor

### Ejecucion basica

```powershell
docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="cambia-esta-clave-en-produccion" `
  taskflow-api:1.0
```

Abre:

- API: http://localhost:8000/api/tareas/
- Personas: http://localhost:8000/api/personas/
- Swagger: http://localhost:8000/api/docs/
- Admin: http://localhost:8000/admin/

### Detener el contenedor

```powershell
docker stop taskflow-api
```

### Reiniciar el contenedor

```powershell
docker start taskflow-api
```

### Eliminar el contenedor

```powershell
docker rm taskflow-api
```

Para eliminarlo aunque este iniciado:

```powershell
docker rm -f taskflow-api
```

## Conservar la base de datos SQLite

Para que la base no desaparezca al eliminar el contenedor, crea un volumen.

```powershell
docker volume create taskflow-data

docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="cambia-esta-clave-en-produccion" `
  -v taskflow-data:/app/data `
  taskflow-api:1.0
```

La configuracion actual usa `BASE_DIR / "db.sqlite3"`, que se encuentra dentro de `/app/db.sqlite3`.

Para conservar esa ruta exactamente:

```powershell
docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="cambia-esta-clave-en-produccion" `
  -v taskflow-data:/app `
  taskflow-api:1.0
```

Sin embargo, montar todo `/app` puede ocultar el codigo de la imagen.

Es mejor que la aplicacion use una ruta configurable para SQLite. Se recomienda configurar `DATABASES` con `/app/data/db.sqlite3` al desplegar.

Ejemplo de configuracion:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv(
            "SQLITE_PATH",
            BASE_DIR / "db.sqlite3",
        ),
    }
}
```

El contenedor puede ejecutarse asi:

```powershell
docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="cambia-esta-clave-en-produccion" `
  -e SQLITE_PATH=/app/data/db.sqlite3 `
  -v taskflow-data:/app/data `
  taskflow-api:1.0
```

## Crear superusuario dentro del contenedor

```powershell
docker exec -it taskflow-api python manage.py createsuperuser
```

Este comando abre de forma interactiva el asistente para crear las credenciales
del superusuario. Solicita:

- Nombre de usuario.
- Correo electronico.
- Contrasena. La contrasena no se muestra al escribirla.

Despues de crear el superusuario, inicia sesion en:

- Admin: http://localhost:8000/admin/
- Swagger: http://localhost:8000/api/docs/

Si necesitas cambiar la contrasena de un usuario existente:

```powershell
docker exec -it taskflow-api python manage.py changepassword admin
```

Este comando solicita la nueva contrasena de forma interactiva y no acepta
la contrasena como parte visible de la linea de comandos.

## Crear una tarea mediante la API

Las operaciones de lectura estan publicas. Para crear, modificar o eliminar
tareas se deben enviar credenciales de un usuario autenticado.

Desde PowerShell, se puede usar el encabezado HTTP Basic Authentication:

```powershell
$body = @{
    codigo = "TF-001"
    titulo = "Mi primera tarea"
    completada = $false
} | ConvertTo-Json -Compress

$credenciales = [Convert]::ToBase64String(
    [Text.Encoding]::ASCII.GetBytes("USUARIO:CONTRASENA")
)

curl.exe -i -X POST "http://localhost:8000/api/tareas/" `
  -H "Content-Type: application/json" `
  -H "Authorization: Basic $credenciales" `
  --data-binary $body
```

No uses comillas dobles sin escapar dentro de `-d` de `curl.exe` porque
PowerShell puede interpretar los campos como varios argumentos. La variable
`$body` creada con `ConvertTo-Json -Compress` evita esos problemas.

Una respuesta correcta devuelve `201 Created` y los datos de la tarea creada.

## Ver logs

```powershell
docker logs -f taskflow-api
```

## Publicar la imagen local

Primero inicia sesion en Docker Hub:

```powershell
docker login
```

Etiqueta la imagen con tu usuario:

```powershell
docker tag taskflow-api:1.0 TU_USUARIO/taskflow-api:1.0
```

Publicala:

```powershell
docker push TU_USUARIO/taskflow-api:1.0
```

Ejecutala desde Docker Hub:

```powershell
docker run --name taskflow-api `
  -p 8000:8000 `
  -e DJANGO_DEBUG=False `
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 `
  -e DJANGO_SECRET_KEY="cambia-esta-clave-en-produccion" `
  -e SQLITE_PATH=/app/data/db.sqlite3 `
  -v taskflow-data:/app/data `
  TU_USUARIO/taskflow-api:1.0
```

## Comandos utiles

Ver contenedores:

```powershell
docker ps -a
```

Ver imagenes:

```powershell
docker images
```

Abrir una consola dentro del contenedor:

```powershell
docker exec -it taskflow-api sh
```

Ejecutar pruebas dentro del contenedor:

```powershell
docker exec taskflow-api python manage.py test api
```

Ejecutar migraciones manualmente:

```powershell
docker exec taskflow-api python manage.py migrate
```

## Comandos usados por el contenedor al iniciar

El Dockerfile ejecuta:

```sh
python manage.py migrate --noinput
python manage.py collectstatic --noinput
gunicorn taskflow.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 120
```

`collectstatic` prepara los archivos de la interfaz y WhiteNoise los sirve desde
Gunicorn, incluyendo el JavaScript que conecta los templates con la API.
