# Uso de la API TaskFlow con Postman

Usa el servidor local de Django como URL base:

```text
http://127.0.0.1:8000/api/tareas/
```

## Iniciar el servidor

Desde PowerShell:

```powershell
cd "D:\Compartido\U_Andes\TaskFlowWeb"
.\env\Scripts\Activate.ps1
python manage.py runserver
```

## Crear un usuario para autenticarse

Si todavía no tienes un usuario, crea uno desde la terminal:

```powershell
python manage.py createsuperuser
```

Ingresa el nombre de usuario, el correo electrónico y la contraseña.

## Importar la colección

1. Abre Postman.
2. Selecciona **Import**.
3. Importa el archivo:

   ```text
   Postman_TaskFlow_API.postman_collection.json
   ```

4. Configura las variables de la colección:
   - `baseUrl`: `http://127.0.0.1:8000`
   - `tareaId`: identificador de la tarea
   - `personaId`: identificador de la persona responsable o autora
   - `proyectoId`: identificador del proyecto; la colección lo guarda al crearlo
   - `sprintId`: identificador del sprint; la colección lo guarda al crearlo
   - `tareaUnoId` y `tareaDosId`: IDs de las tareas de prueba; la colección los guarda al crearlas
   - `apiUsername`: nombre del usuario creado
   - `apiPassword`: contraseña del usuario creado

La colección usa **Basic Authentication**. Las consultas `GET` pueden realizarse sin autenticación; `POST`, `PUT`, `PATCH` y `DELETE` requieren las credenciales configuradas.

Para ejecutar las pruebas de proyectos, sprints, tareas y personas, usa **Run collection** sobre la colección completa. Las carpetas **Proyectos** y **Sprints** se ejecutan antes de **Tareas**: la colección conserva `proyectoId` y `sprintId` para asociar las tareas. La colección comprueba que una persona asociada a tareas no se pueda eliminar (`409 Conflict`) y, al final, elimina primero las tareas y personas de prueba, luego el sprint y el proyecto.

## Interfaz web

La interfaz HTML está disponible en `/`, `/proyectos/`, `/sprints/`, `/tareas/` y `/personas/`. Sus listados, detalles y formularios consultan y modifican los datos usando los endpoints `/api/...` desde el navegador. Inicia sesión en `/login/` para crear, editar o eliminar; las solicitudes del navegador usan la sesión de Django y el token CSRF de la página.

## CRUD de proyectos

Los proyectos se administran en `/api/proyectos/`:

| Operación | Método y ruta |
|---|---|
| Listar | `GET /api/proyectos/` |
| Crear | `POST /api/proyectos/` |
| Consultar | `GET /api/proyectos/<id>/` |
| Actualizar | `PUT` o `PATCH /api/proyectos/<id>/` |
| Eliminar | `DELETE /api/proyectos/<id>/` |

Para crear un proyecto, autentícate y envía un JSON como este:

```json
{
  "nombre": "TaskFlow",
  "descripcion": "Gestión de tareas",
  "activo": true
}
```

`id`, `fecha_creacion` y `fecha_actualizacion` los genera el servidor. La respuesta de creación incluye esos campos. La API permite filtrar por `activo`, buscar por `nombre` o `descripcion`, y ordenar los resultados.

## CRUD de sprints

Cada sprint pertenece a un proyecto. Para listar únicamente los sprints de un proyecto, usa `GET /api/sprints/?proyecto=<id>`. La búsqueda `?search=...` encuentra coincidencias tanto en el nombre del sprint como en el nombre del proyecto.

Al ejecutar la colección completa, primero se crea el proyecto y su ID se guarda en `proyectoId`; luego se usa para crear el sprint.

| Operación | Método y ruta |
|---|---|
| Listar | `GET /api/sprints/` |
| Filtrar por proyecto | `GET /api/sprints/?proyecto=<id>` |
| Crear | `POST /api/sprints/` |
| Consultar | `GET /api/sprints/<id>/` |
| Actualizar | `PUT` o `PATCH /api/sprints/<id>/` |
| Eliminar | `DELETE /api/sprints/<id>/` |

Para crear un sprint, envía el identificador de un proyecto existente y ambas fechas:

```json
{
  "proyecto": 1,
  "nombre": "Sprint 1",
  "fecha_inicio": "2026-12-01",
  "fecha_fin": "2026-12-14",
  "activo": true
}
```

Las fechas son obligatorias y la fecha fin no puede ser anterior a la fecha de inicio. Si un proyecto tiene sprints asociados, la API responde `409 Conflict` al intentar eliminarlo.

La API también responde `409 Conflict` si se intenta eliminar una persona que todavía está asociada a tareas. Elimina o reasigna primero esas tareas.

## Usar Swagger

También puedes probar la API desde:

```text
http://127.0.0.1:8000/api/docs/
```

Selecciona **Authorize**, ingresa las credenciales y prueba los endpoints directamente desde el navegador.

## Ejecutar el CRUD

1. Ejecuta **Crear tarea** con `POST`.
2. Copia el `id` de la respuesta.
3. Asigna ese valor a la variable `tareaId`.
4. Ejecuta las operaciones de consultar, actualizar o eliminar.

Las tareas nuevas requieren el ID de un sprint en el campo `sprint`. Las tareas que ya existían antes de esta relación pueden seguir temporalmente sin sprint; asígnales uno con `PATCH /api/tareas/<id>/` y el cuerpo `{"sprint": 1}`.
Las respuestas de tareas incluyen el ID del sprint (`sprint`), su nombre (`sprint_nombre`) y el ID del proyecto derivado (`proyecto_id`). Para filtrar por sprint, usa `GET /api/tareas/?sprint=<id>`.

Ejemplo de cuerpo para crear una tarea:

```json
{
  "codigo": "TF-001",
  "titulo": "Estudiar Django",
  "alcance": "Crear el primer endpoint",
  "prioridad": "media",
  "estado": "pendiente",
  "sprint": "1",
  "fecha_inicio": "2026-11-21",
  "fecha_entrega": "2026-11-28",
  "responsable": "1",
  "categoria": "Desarrollo",
  "autor": "1",
  "area": "Tecnología",
  "completada": false
}
```

## Consultas adicionales

Filtrar por estado:

```text
GET /api/tareas/?completada=false
```

Buscar por título o descripción:

```text
GET /api/tareas/?search=Django
```

Ordenar por fecha de creación:

```text
GET /api/tareas/?ordering=-fecha_creacion
```

Consultar una página:

```text
GET /api/tareas/?page=2
```

Los filtros también pueden combinarse:

```text
GET /api/tareas/?completada=false&search=Django&ordering=-fecha_creacion
```

La colección incluida usa autenticación Basic. En Postman, establece las variables
`apiUsername` y `apiPassword` con un usuario creado en Django.

Puedes crear uno con:

```powershell
python manage.py createsuperuser
```

## Crear una tarea - POST

1. Selecciona el método `POST`.
2. Ingresa:

   ```text
   http://127.0.0.1:8000/api/tareas/
   ```

3. Abre la pestaña **Body**.
4. Selecciona **raw** y el tipo **JSON**.
5. Envía:

   ```json
   {
     "codigo": "TF-001",
     "titulo": "Estudiar Django",
     "alcance": "Crear el primer endpoint",
     "prioridad": "media",
     "estado": "pendiente",
     "sprint": "1",
     "fecha_inicio": "2026-11-21",
     "fecha_entrega": "2026-11-28",
     "responsable": "1",
     "autor": "1",
     "completada": false
   }
   ```

Debería devolver `201 Created`.

## Listar todas las tareas - GET

1. Selecciona el método `GET`.
2. Ingresa:

   ```text
   http://127.0.0.1:8000/api/tareas/
   ```

No envíes body. Debería devolver `200 OK` y una lista de tareas.

## Consultar una tarea - GET

1. Selecciona el método `GET`.
2. Reemplaza `1` por el identificador de la tarea:

   ```text
   http://127.0.0.1:8000/api/tareas/1/
   ```

## Actualizar parcialmente una tarea - PATCH

1. Selecciona el método `PATCH`.
2. Ingresa la URL de la tarea:

   ```text
   http://127.0.0.1:8000/api/tareas/1/
   ```

3. En **Body**, selecciona **raw** y **JSON**.
4. Envía solo los campos que quieres cambiar:

   ```json
   {
     "estado": "completada",
     "completada": true
   }
   ```

Debería devolver `200 OK`.

## Reemplazar una tarea - PUT

1. Selecciona el método `PUT`.
2. Ingresa:

   ```text
   http://127.0.0.1:8000/api/tareas/1/
   ```

3. En **Body**, selecciona **raw** y **JSON**.
4. Envía todos los campos editables:

   ```json
   {
     "codigo": "TF-001",
     "titulo": "Estudiar Django",
     "alcance": "Crear y probar el endpoint",
     "prioridad": "media",
     "estado": "completada",
     "sprint": "1",
     "fecha_inicio": "2026-11-21",
     "fecha_entrega": "2026-11-28",
     "responsable": "1",
     "autor": "1",
     "completada": true
   }
   ```

## Eliminar una tarea - DELETE

1. Selecciona el método `DELETE`.
2. Ingresa:

   ```text
   http://127.0.0.1:8000/api/tareas/1/
   ```

No envíes body. Debería devolver `204 No Content`.

## Iniciar el servidor

Desde PowerShell, dentro de la carpeta del proyecto:

```powershell
cd "D:\Compartido\U_Andes\TaskFlowWeb"
.\env\Scripts\Activate.ps1
python manage.py runserver
```

Para desactivar el entorno virtual:

```powershell
deactivate
```
