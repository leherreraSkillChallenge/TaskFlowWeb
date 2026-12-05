(() => {
    const API_ROOT = "/api/";
    const authenticated = document.body.dataset.authenticated === "true";

    class ApiError extends Error {
        constructor(status, payload) {
            super(errorText(payload));
            this.status = status;
            this.payload = payload;
        }
    }

    function errorText(payload) {
        if (typeof payload === "string") return payload;
        if (payload?.detail) return payload.detail;
        if (payload && typeof payload === "object") {
            return Object.values(payload)
                .flat()
                .filter((value) => typeof value === "string")
                .join(" ");
        }
        return "Ocurrió un error al comunicarse con la API.";
    }

    async function apiRequest(url, options = {}) {
        const headers = { Accept: "application/json", ...options.headers };
        const request = {
            method: options.method || "GET",
            credentials: "same-origin",
            headers,
        };
        if (options.body !== undefined) {
            headers["Content-Type"] = "application/json";
            request.body = JSON.stringify(options.body);
        }
        if (request.method !== "GET") {
            const csrfToken = document.querySelector(
                'input[name="csrfmiddlewaretoken"]',
            )?.value;
            if (csrfToken) headers["X-CSRFToken"] = csrfToken;
        }

        const response = await fetch(url, request);
        if (response.status === 204) return null;
        const payload = await response.json().catch(() => null);
        if (!response.ok) throw new ApiError(response.status, payload);
        return payload;
    }

    function endpoint(resource, id = null) {
        return `${API_ROOT}${resource}/${id === null ? "" : `${id}/`}`;
    }

    async function getAll(resource, params = new URLSearchParams()) {
        const items = [];
        let url = new URL(endpoint(resource), window.location.origin);
        url.search = params.toString();
        while (url) {
            const page = await apiRequest(url.toString());
            if (Array.isArray(page)) {
                items.push(...page);
                break;
            }
            items.push(...(page.results || []));
            if (!page.next) break;
            const next = new URL(page.next, window.location.origin);
            if (next.origin !== window.location.origin) {
                throw new Error("La API devolvió un enlace de paginación externo.");
            }
            url = next;
        }
        return items;
    }

    function showError(element, error) {
        if (!element) return;
        element.textContent = error.message || String(error);
        element.classList.remove("d-none");
        if (error.status === 403 && !authenticated) {
            const login = document.createElement("a");
            login.href = "/login/";
            login.className = "alert-link ms-1";
            login.textContent = "Inicia sesión";
            element.append(" ", login);
        }
    }

    function pageError(error, container = document.querySelector("[data-api-error]")) {
        showError(container, error);
    }

    function esc(value) {
        return String(value ?? "").replace(/[&<>"']/g, (character) => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;",
        })[character]);
    }

    function activeBadge(active, singular = false) {
        const label = active ? (singular ? "Activo" : "Activa") : (singular ? "Inactivo" : "Inactiva");
        return `<span class="badge ${active ? "text-bg-success" : "text-bg-secondary"}">${label}</span>`;
    }

    function dateLabel(value, includeTime = false) {
        if (!value) return "—";
        const date = new Date(`${value}${value.length === 10 ? "T00:00:00" : ""}`);
        if (Number.isNaN(date.getTime())) return esc(value);
        const options = includeTime
            ? { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }
            : { day: "2-digit", month: "2-digit", year: "numeric" };
        return new Intl.DateTimeFormat("es-CO", options).format(date);
    }

    function stateLabel(value) {
        return {
            pendiente: "Pendiente",
            en_progreso: "En progreso",
            completada: "Completada",
        }[value] || esc(value) || "—";
    }

    function priorityLabel(value) {
        return {
            baja: "Baja",
            media: "Media",
            alta: "Alta",
        }[value] || esc(value) || "—";
    }

    function webPath(resource, id) {
        return `/${resource}/${Number(id)}/`;
    }

    function actionLinks(resource, id) {
        const detail = webPath(resource, id);
        return `<td class="text-nowrap"><a class="btn btn-sm btn-outline-primary" href="${detail}">Ver</a>${authenticated ? ` <a class="btn btn-sm btn-outline-secondary" href="${detail}editar/">Editar</a>` : ""}</td>`;
    }

    function setEmpty(tbody, message, columns) {
        tbody.innerHTML = `<tr><td colspan="${columns}" class="text-center text-secondary py-4">${esc(message)}</td></tr>`;
    }

    function listParams() {
        const params = new URLSearchParams(window.location.search);
        if (params.has("q")) {
            params.set("search", params.get("q"));
            params.delete("q");
        }
        return params;
    }

    function pageLink(apiUrl) {
        if (!apiUrl) return "";
        const apiPage = new URL(apiUrl, window.location.origin);
        const page = apiPage.searchParams.get("page");
        const current = new URL(window.location.href);
        if (page) current.searchParams.set("page", page);
        else current.searchParams.delete("page");
        return `${current.pathname}${current.search}`;
    }

    function renderPagination(container, payload) {
        if (!container) return;
        const previous = payload.previous ? pageLink(payload.previous) : "";
        const next = payload.next ? pageLink(payload.next) : "";
        const currentPage = Number(new URLSearchParams(window.location.search).get("page") || 1);
        const count = Number(payload.count || 0);
        const pageSize = 20;
        const pages = Math.max(1, Math.ceil(count / pageSize));
        container.innerHTML = `<nav aria-label="Paginación"><ul class="pagination pagination-sm mb-0"><li class="page-item ${previous ? "" : "disabled"}"><a class="page-link" ${previous ? `href="${esc(previous)}"` : ""}>Anterior</a></li><li class="page-item disabled"><span class="page-link">Página ${currentPage} de ${pages}</span></li><li class="page-item ${next ? "" : "disabled"}"><a class="page-link" ${next ? `href="${esc(next)}"` : ""}>Siguiente</a></li></ul></nav>`;
    }

    let projectNamesById = new Map();

    async function setupFilterOptions() {
        const selects = [...document.querySelectorAll("select[data-api-options]")];
        const projectSelects = selects.filter((select) => select.dataset.apiOptions === "proyectos");
        const sprintSelects = selects.filter((select) => select.dataset.apiOptions === "sprints");
        if (projectSelects.length) {
            const projects = await getAll("proyectos");
            projectNamesById = new Map(projects.map((project) => [project.id, project.nombre]));
            for (const select of projectSelects) {
                const selected = new URLSearchParams(window.location.search).get(select.name) || "";
                select.innerHTML = `<option value="">${esc(select.dataset.placeholder || "Selecciona una opción")}</option>${projects.map((item) => `<option value="${Number(item.id)}" ${String(item.id) === selected ? "selected" : ""}>${esc(item.nombre)}</option>`).join("")}`;
            }
        }
        if (sprintSelects.length) {
            if (!projectNamesById.size) {
                const projects = await getAll("proyectos");
                projectNamesById = new Map(projects.map((project) => [project.id, project.nombre]));
            }
            const sprints = await getAll("sprints");
            for (const select of sprintSelects) {
                const selected = new URLSearchParams(window.location.search).get(select.name) || "";
                select.innerHTML = `<option value="">${esc(select.dataset.placeholder || "Selecciona una opción")}</option>${sprints.map((item) => `<option value="${Number(item.id)}" ${String(item.id) === selected ? "selected" : ""}>${esc(projectNamesById.get(item.proyecto) || "Proyecto")} · ${esc(item.nombre)}</option>`).join("")}`;
            }
        }
    }

    async function renderList(tbody) {
        const resource = tbody.dataset.apiList;
        const params = listParams();
        const pageUrl = new URL(endpoint(resource), window.location.origin);
        pageUrl.search = params.toString();
        const payload = await apiRequest(pageUrl.toString());
        const items = Array.isArray(payload) ? payload : payload.results || [];
        if (!items.length) {
            setEmpty(tbody, tbody.dataset.emptyMessage || "No hay registros.", resource === "tareas" ? 7 : resource === "sprints" ? 5 : resource === "proyectos" ? 5 : 4);
            renderPagination(document.querySelector("[data-api-pagination]"), payload);
            return;
        }

        let projects = [];
        let sprints = [];
        let people = [];
        if (resource !== "proyectos") projects = await getAll("proyectos");
        if (resource === "tareas") {
            [sprints, people] = await Promise.all([getAll("sprints"), getAll("personas")]);
        }
        if (resource === "proyectos") sprints = await getAll("sprints");
        const projectMap = new Map(projects.map((item) => [item.id, item]));
        const sprintMap = new Map(sprints.map((item) => [item.id, item]));
        const personMap = new Map(people.map((item) => [item.id, item]));
        const sprintCounts = new Map();
        if (resource === "proyectos") {
            for (const sprint of sprints) {
                sprintCounts.set(sprint.proyecto, (sprintCounts.get(sprint.proyecto) || 0) + 1);
            }
        }

        tbody.innerHTML = items.map((item) => {
            if (resource === "proyectos") {
                return `<tr><td><a class="fw-semibold" href="${webPath(resource, item.id)}">${esc(item.nombre)}</a></td><td>${esc(item.descripcion || "—").slice(0, 90)}</td><td>${activeBadge(item.activo, true)}</td><td>${sprintCounts.get(item.id) || 0}</td>${actionLinks(resource, item.id)}</tr>`;
            }
            if (resource === "sprints") {
                const project = projectMap.get(item.proyecto);
                return `<tr><td><a class="fw-semibold" href="${webPath(resource, item.id)}">${esc(item.nombre)}</a></td><td><a href="${webPath("proyectos", item.proyecto)}">${esc(project?.nombre || "—")}</a></td><td>${dateLabel(item.fecha_inicio)} – ${dateLabel(item.fecha_fin)}</td><td>${activeBadge(item.activo, true)}</td>${actionLinks(resource, item.id)}</tr>`;
            }
            if (resource === "tareas") {
                const sprint = sprintMap.get(item.sprint);
                const project = projectMap.get(sprint?.proyecto);
                const person = personMap.get(item.responsable);
                const badge = item.prioridad === "alta" ? "text-bg-danger" : item.prioridad === "media" ? "text-bg-warning" : "text-bg-info";
                return `<tr><td>${esc(item.codigo)}</td><td><a class="fw-semibold" href="${webPath(resource, item.id)}">${esc(item.titulo)}</a></td><td>${esc(project?.nombre || "—")} / ${esc(sprint?.nombre || item.sprint_nombre || "—")}</td><td>${esc(person?.nombre || "—")}</td><td><span class="badge ${badge}">${priorityLabel(item.prioridad)}</span></td><td>${stateLabel(item.estado)}</td>${actionLinks(resource, item.id)}</tr>`;
            }
            return `<tr><td><a class="fw-semibold" href="${webPath(resource, item.id)}">${esc(item.nombre)}</a></td><td>${esc(item.correo || "—")}</td><td>${activeBadge(item.activo)}</td>${actionLinks(resource, item.id)}</tr>`;
        }).join("");
        renderPagination(document.querySelector("[data-api-pagination]"), payload);
    }

    function taskRows(tasks, people = new Map()) {
        return tasks.map((task) => {
            const person = people.get(task.responsable);
            return `<tr><td>${esc(task.codigo)}</td><td><a class="fw-semibold" href="${webPath("tareas", task.id)}">${esc(task.titulo)}</a></td><td>${esc(person?.nombre || "—")}</td><td>${priorityLabel(task.prioridad)}</td><td>${stateLabel(task.estado)}</td><td><a class="btn btn-sm btn-outline-primary" href="${webPath("tareas", task.id)}">Ver</a></td></tr>`;
        }).join("");
    }

    async function renderProjectDetail(container, id) {
        const [project, sprints, tasks] = await Promise.all([
            apiRequest(endpoint("proyectos", id)),
            getAll("sprints", new URLSearchParams({ proyecto: id })),
            getAll("tareas"),
        ]);
        const countTasks = new Map();
        for (const task of tasks) countTasks.set(task.sprint, (countTasks.get(task.sprint) || 0) + 1);
        container.innerHTML = `<nav aria-label="breadcrumb"><ol class="breadcrumb"><li class="breadcrumb-item"><a href="/proyectos/">Proyectos</a></li><li class="breadcrumb-item active">${esc(project.nombre)}</li></ol></nav><div class="card shadow-sm mb-4"><div class="card-body d-flex flex-wrap justify-content-between align-items-start gap-3"><div><h1 class="h2">${esc(project.nombre)}</h1><p class="description text-secondary mb-2">${esc(project.descripcion || "Sin descripción.")}</p>${activeBadge(project.activo, true)}</div>${authenticated ? `<div class="d-flex gap-2"><a class="btn btn-outline-primary" href="${webPath("proyectos", id)}editar/">Editar</a><a class="btn btn-outline-danger" href="${webPath("proyectos", id)}eliminar/">Eliminar</a><a class="btn btn-primary" href="${webPath("proyectos", id)}sprints/nuevo/">Crear sprint</a></div>` : ""}</div></div><div class="d-flex justify-content-between align-items-center mb-3"><h2 class="h4 mb-0">Sprints del proyecto</h2><span class="badge text-bg-light">${sprints.length} sprints</span></div><div class="card shadow-sm"><div class="table-responsive"><table class="table table-hover align-middle mb-0"><thead class="table-light"><tr><th>Sprint</th><th>Fechas</th><th>Estado</th><th>Tareas</th><th></th></tr></thead><tbody>${sprints.length ? sprints.map((sprint) => `<tr><td><a class="fw-semibold" href="${webPath("sprints", sprint.id)}">${esc(sprint.nombre)}</a></td><td>${dateLabel(sprint.fecha_inicio)} – ${dateLabel(sprint.fecha_fin)}</td><td>${activeBadge(sprint.activo, true)}</td><td>${countTasks.get(sprint.id) || 0}</td><td><a class="btn btn-sm btn-outline-primary" href="${webPath("sprints", sprint.id)}">Ver</a></td></tr>`).join("") : '<tr><td colspan="5" class="text-center text-secondary py-4">Este proyecto todavía no tiene sprints.</td></tr>'}</tbody></table></div></div>`;
    }

    async function renderSprintDetail(container, id) {
        const sprint = await apiRequest(endpoint("sprints", id));
        const [project, tasks, people] = await Promise.all([
            apiRequest(endpoint("proyectos", sprint.proyecto)),
            getAll("tareas", new URLSearchParams({ sprint: id })),
            getAll("personas"),
        ]);
        const personMap = new Map(people.map((person) => [person.id, person]));
        container.innerHTML = `<nav aria-label="breadcrumb"><ol class="breadcrumb"><li class="breadcrumb-item"><a href="${webPath("proyectos", project.id)}">${esc(project.nombre)}</a></li><li class="breadcrumb-item active">${esc(sprint.nombre)}</li></ol></nav><div class="card shadow-sm mb-4"><div class="card-body d-flex flex-wrap justify-content-between align-items-start gap-3"><div><h1 class="h2">${esc(sprint.nombre)}</h1><p class="text-secondary mb-2">Proyecto: <a href="${webPath("proyectos", project.id)}">${esc(project.nombre)}</a></p><p class="mb-2">${dateLabel(sprint.fecha_inicio)} – ${dateLabel(sprint.fecha_fin)}</p>${activeBadge(sprint.activo, true)}</div>${authenticated ? `<div class="d-flex gap-2"><a class="btn btn-outline-primary" href="${webPath("sprints", id)}editar/">Editar</a><a class="btn btn-outline-danger" href="${webPath("sprints", id)}eliminar/">Eliminar</a><a class="btn btn-primary" href="${webPath("sprints", id)}tareas/nueva/">Crear tarea</a></div>` : ""}</div></div><div class="d-flex justify-content-between align-items-center mb-3"><h2 class="h4 mb-0">Tareas del sprint</h2><span class="badge text-bg-light">${tasks.length} tareas</span></div><div class="card shadow-sm"><div class="table-responsive"><table class="table table-hover align-middle mb-0"><thead class="table-light"><tr><th>Código</th><th>Tarea</th><th>Responsable</th><th>Prioridad</th><th>Estado</th><th></th></tr></thead><tbody>${tasks.length ? taskRows(tasks, personMap) : '<tr><td colspan="6" class="text-center text-secondary py-4">Este sprint todavía no tiene tareas.</td></tr>'}</tbody></table></div></div>`;
    }

    async function renderTaskDetail(container, id) {
        const task = await apiRequest(endpoint("tareas", id));
        const [sprint, project, people] = await Promise.all([
            apiRequest(endpoint("sprints", task.sprint)),
            apiRequest(endpoint("proyectos", task.proyecto_id)),
            getAll("personas"),
        ]);
        const personMap = new Map(people.map((person) => [person.id, person]));
        const responsible = personMap.get(task.responsable);
        const author = personMap.get(task.autor);
        container.innerHTML = `<nav aria-label="breadcrumb"><ol class="breadcrumb"><li class="breadcrumb-item"><a href="${webPath("proyectos", project.id)}">${esc(project.nombre)}</a></li><li class="breadcrumb-item"><a href="${webPath("sprints", sprint.id)}">${esc(sprint.nombre)}</a></li><li class="breadcrumb-item active">${esc(task.codigo)}</li></ol></nav><div class="card shadow-sm"><div class="card-header bg-white d-flex flex-wrap justify-content-between align-items-center gap-2"><div><span class="text-secondary">${esc(task.codigo)}</span><h1 class="h3 mb-0">${esc(task.titulo)}</h1></div>${authenticated ? `<div class="d-flex gap-2"><a class="btn btn-outline-primary" href="${webPath("tareas", id)}editar/">Editar</a><a class="btn btn-outline-danger" href="${webPath("tareas", id)}eliminar/">Eliminar</a></div>` : ""}</div><div class="card-body"><p class="description">${esc(task.alcance || "Sin descripción.")}</p><dl class="row mb-0"><dt class="col-sm-4">Proyecto / Sprint</dt><dd class="col-sm-8"><a href="${webPath("proyectos", project.id)}">${esc(project.nombre)}</a> / <a href="${webPath("sprints", sprint.id)}">${esc(sprint.nombre)}</a></dd><dt class="col-sm-4">Estado</dt><dd class="col-sm-8">${stateLabel(task.estado)}</dd><dt class="col-sm-4">Prioridad</dt><dd class="col-sm-8">${priorityLabel(task.prioridad)}</dd><dt class="col-sm-4">Fecha de inicio</dt><dd class="col-sm-8">${dateLabel(task.fecha_inicio)}</dd><dt class="col-sm-4">Fecha de entrega</dt><dd class="col-sm-8">${dateLabel(task.fecha_entrega)}</dd><dt class="col-sm-4">Responsable</dt><dd class="col-sm-8">${esc(responsible?.nombre || "—")}</dd><dt class="col-sm-4">Autor</dt><dd class="col-sm-8">${esc(author?.nombre || "—")}</dd><dt class="col-sm-4">Categoría / Área</dt><dd class="col-sm-8">${esc(task.categoria || "—")} / ${esc(task.area || "—")}</dd><dt class="col-sm-4">Actualizada</dt><dd class="col-sm-8">${dateLabel(task.fecha_actualizacion, true)}</dd></dl></div></div>`;
    }

    async function renderPersonDetail(container, id) {
        const [person, tasks, sprints, projects] = await Promise.all([
            apiRequest(endpoint("personas", id)),
            getAll("tareas"),
            getAll("sprints"),
            getAll("proyectos"),
        ]);
        const sprintMap = new Map(sprints.map((sprint) => [sprint.id, sprint]));
        const projectMap = new Map(projects.map((project) => [project.id, project]));
        const relatedTasks = (field) => tasks.filter((task) => task[field] === person.id);
        const taskLinks = (rows) => rows.length ? rows.map((task) => {
            const sprint = sprintMap.get(task.sprint);
            const project = projectMap.get(sprint?.proyecto);
            return `<a class="list-group-item list-group-item-action" href="${webPath("tareas", task.id)}"><span class="fw-semibold">${esc(task.codigo)} · ${esc(task.titulo)}</span><span class="d-block small text-secondary">${esc(project?.nombre || "—")} / ${esc(sprint?.nombre || "—")}</span></a>`;
        }).join("") : '<div class="list-group-item text-secondary">No tiene tareas relacionadas.</div>';
        container.innerHTML = `<div class="card shadow-sm mb-4"><div class="card-body d-flex flex-wrap justify-content-between align-items-start gap-3"><div><h1 class="h2">${esc(person.nombre)}</h1><p class="text-secondary">${esc(person.correo || "Sin correo registrado")}</p>${activeBadge(person.activo)}</div>${authenticated ? `<div class="d-flex gap-2"><a class="btn btn-outline-primary" href="${webPath("personas", id)}editar/">Editar</a><a class="btn btn-outline-danger" href="${webPath("personas", id)}eliminar/">Eliminar</a></div>` : ""}</div></div><div class="row g-4"><section class="col-lg-6"><h2 class="h4">Tareas asignadas</h2><div class="card shadow-sm"><div class="list-group list-group-flush">${taskLinks(relatedTasks("responsable"))}</div></div></section><section class="col-lg-6"><h2 class="h4">Tareas creadas</h2><div class="card shadow-sm"><div class="list-group list-group-flush">${taskLinks(relatedTasks("autor"))}</div></div></section></div>`;
    }

    async function loadDetail() {
        const container = document.querySelector("[data-api-detail]");
        if (!container) return;
        const renderers = {
            proyectos: renderProjectDetail,
            sprints: renderSprintDetail,
            tareas: renderTaskDetail,
            personas: renderPersonDetail,
        };
        await renderers[container.dataset.apiResource](container, container.dataset.apiId);
    }

    async function loadDashboard() {
        const [projects, sprints, tasks] = await Promise.all([
            getAll("proyectos"),
            getAll("sprints"),
            getAll("tareas"),
        ]);
        const now = new Date();
        const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
        const pending = tasks.filter((task) => task.estado !== "completada");
        const completed = tasks.filter((task) => task.estado === "completada");
        const overdue = pending.filter((task) => task.fecha_entrega && task.fecha_entrega < today);
        const setStat = (name, value) => {
            const element = document.querySelector(`[data-stat="${name}"]`);
            if (element) element.textContent = String(value);
        };
        setStat("active-projects", projects.filter((project) => project.activo).length);
        setStat("total-projects", projects.length);
        setStat("active-sprints", sprints.filter((sprint) => sprint.activo).length);
        setStat("total-sprints", sprints.length);
        setStat("pending-tasks", pending.length);
        setStat("total-tasks", tasks.length);
        setStat("overdue-tasks", overdue.length);
        setStat("completed-tasks", completed.length);
        if (overdue.length) document.querySelector('[data-stat="overdue-tasks"]').classList.add("text-danger");

        const sprintCounts = new Map();
        const taskCounts = new Map();
        const sprintTaskCounts = new Map();
        for (const sprint of sprints) sprintCounts.set(sprint.proyecto, (sprintCounts.get(sprint.proyecto) || 0) + 1);
        const sprintMap = new Map(sprints.map((sprint) => [sprint.id, sprint]));
        for (const task of tasks) {
            const projectId = sprintMap.get(task.sprint)?.proyecto;
            taskCounts.set(projectId, (taskCounts.get(projectId) || 0) + 1);
            sprintTaskCounts.set(task.sprint, (sprintTaskCounts.get(task.sprint) || 0) + 1);
        }
        const projectBody = document.querySelector("[data-dashboard-projects]");
        projectBody.innerHTML = projects.length ? projects.slice(0, 5).map((project) => `<tr><td><a href="${webPath("proyectos", project.id)}">${esc(project.nombre)}</a></td><td>${activeBadge(project.activo, true)}</td><td>${sprintCounts.get(project.id) || 0}</td><td>${taskCounts.get(project.id) || 0}</td></tr>`).join("") : '<tr><td colspan="4" class="text-center text-secondary py-4">Aún no hay proyectos. Crea el primero para comenzar.</td></tr>';

        const projectMap = new Map(projects.map((project) => [project.id, project]));
        const recentSprints = [...sprints].sort((a, b) => b.fecha_inicio.localeCompare(a.fecha_inicio)).slice(0, 5);
        document.querySelector("[data-dashboard-sprints]").innerHTML = recentSprints.length ? recentSprints.map((sprint) => `<a class="list-group-item list-group-item-action d-flex justify-content-between gap-3" href="${webPath("sprints", sprint.id)}"><span><span class="d-block fw-semibold">${esc(sprint.nombre)}</span><span class="small text-secondary">${esc(projectMap.get(sprint.proyecto)?.nombre || "—")} · ${dateLabel(sprint.fecha_inicio)}–${dateLabel(sprint.fecha_fin)}</span></span><span class="badge text-bg-light align-self-center">${sprintTaskCounts.get(sprint.id) || 0} tareas</span></a>`).join("") : '<div class="list-group-item text-secondary">Todavía no hay sprints.</div>';

        const recentTasks = [...tasks].sort((a, b) => b.fecha_creacion.localeCompare(a.fecha_creacion)).slice(0, 5);
        document.querySelector("[data-dashboard-tasks]").innerHTML = recentTasks.length ? recentTasks.map((task) => {
            const sprint = sprintMap.get(task.sprint);
            return `<tr><td>${esc(task.codigo)}</td><td><a href="${webPath("tareas", task.id)}">${esc(task.titulo)}</a></td><td>${esc(projectMap.get(sprint?.proyecto)?.nombre || "—")} / ${esc(sprint?.nombre || "—")}</td><td>${stateLabel(task.estado)}</td><td>${dateLabel(task.fecha_entrega)}</td></tr>`;
        }).join("") : '<tr><td colspan="5" class="text-center text-secondary py-4">Aún no hay tareas registradas.</td></tr>';
    }

    const fieldSchemas = {
        proyectos: [
            { name: "nombre", label: "Nombre", type: "text", required: true },
            { name: "descripcion", label: "Descripción", type: "textarea" },
            { name: "activo", label: "Activo", type: "checkbox", defaultValue: true },
        ],
        sprints: [
            { name: "proyecto", label: "Proyecto", type: "relation", resource: "proyectos", required: true },
            { name: "nombre", label: "Nombre", type: "text", required: true },
            { name: "fecha_inicio", label: "Fecha de inicio", type: "date", required: true },
            { name: "fecha_fin", label: "Fecha fin", type: "date", required: true },
            { name: "activo", label: "Activo", type: "checkbox", defaultValue: true },
        ],
        personas: [
            { name: "nombre", label: "Nombre", type: "text", required: true },
            { name: "correo", label: "Correo", type: "email" },
            { name: "activo", label: "Activa", type: "checkbox", defaultValue: true },
        ],
        tareas: [
            { name: "codigo", label: "Código", type: "text", required: true },
            { name: "titulo", label: "Título", type: "text", required: true },
            { name: "alcance", label: "Alcance", type: "textarea" },
            { name: "prioridad", label: "Prioridad", type: "select", options: [["baja", "Baja"], ["media", "Media"], ["alta", "Alta"]], defaultValue: "media" },
            { name: "estado", label: "Estado", type: "select", options: [["pendiente", "Pendiente"], ["en_progreso", "En progreso"], ["completada", "Completada"]], defaultValue: "pendiente" },
            { name: "sprint", label: "Sprint", type: "relation", resource: "sprints", required: true },
            { name: "fecha_inicio", label: "Fecha de inicio", type: "date" },
            { name: "fecha_entrega", label: "Fecha de entrega", type: "date" },
            { name: "responsable", label: "Responsable", type: "relation", resource: "personas", optional: true },
            { name: "categoria", label: "Categoría", type: "text" },
            { name: "autor", label: "Autor", type: "relation", resource: "personas", optional: true },
            { name: "area", label: "Área", type: "text" },
        ],
    };

    async function relationOptions(field) {
        const items = await getAll(field.resource);
        if (field.resource === "sprints") {
            const projects = await getAll("proyectos");
            const projectMap = new Map(projects.map((project) => [project.id, project.nombre]));
            return items.map((item) => [item.id, `${projectMap.get(item.proyecto) || "Proyecto"} · ${item.nombre}`]);
        }
        return items.map((item) => [item.id, item.nombre]);
    }

    function fieldMarkup(field, value, options = [], locked = false) {
        const id = `field-${field.name}`;
        const required = field.required && !locked ? "required" : "";
        if (field.type === "checkbox") {
            return `<div class="form-check mb-3"><input class="form-check-input" id="${id}" name="${field.name}" type="checkbox" ${value ? "checked" : ""}><label class="form-check-label" for="${id}">${esc(field.label)}</label><div class="invalid-feedback d-block" data-field-error="${field.name}"></div></div>`;
        }
        let control;
        if (field.type === "textarea") {
            control = `<textarea class="form-control" id="${id}" name="${field.name}" rows="3" ${required}>${esc(value)}</textarea>`;
        } else if (field.type === "select" || field.type === "relation") {
            const allOptions = field.optional ? [["", "—"]] : [];
            allOptions.push(...options);
            control = `<select class="form-select" id="${id}" name="${field.name}" ${required}>${allOptions.map(([optionValue, label]) => `<option value="${esc(optionValue)}" ${String(optionValue) === String(value ?? "") ? "selected" : ""}>${esc(label)}</option>`).join("")}</select>`;
        } else {
            control = `<input class="form-control" id="${id}" name="${field.name}" type="${field.type}" value="${esc(value)}" ${required}>`;
        }
        return `<div class="mb-3"><label class="form-label" for="${id}">${esc(field.label)}</label>${control}${locked ? '<div class="form-text">Este valor se asigna desde el registro relacionado.</div>' : ""}<div class="invalid-feedback d-block" data-field-error="${field.name}"></div></div>`;
    }

    async function renderForm(form) {
        const resource = form.dataset.apiResource;
        const recordId = form.dataset.apiId;
        const parentResource = form.dataset.parentResource;
        const parentId = form.dataset.parentId;
        const initial = recordId ? await apiRequest(endpoint(resource, recordId)) : {};
        const fields = fieldSchemas[resource];
        const markup = [];
        for (const field of fields) {
            let value = initial[field.name] ?? field.defaultValue ?? (field.type === "checkbox" ? false : "");
            if (!recordId && parentResource === "proyectos" && field.name === "proyecto") value = parentId;
            if (!recordId && parentResource === "sprints" && field.name === "sprint") value = parentId;
            const locked = !recordId && ((field.name === "proyecto" && parentResource === "proyectos") || (field.name === "sprint" && parentResource === "sprints"));
            const options = field.type === "relation" ? await relationOptions(field) : field.options || [];
            markup.push(fieldMarkup(field, value, options, locked));
        }
        form.querySelector("[data-api-fields]").innerHTML = markup.join("");
        if (parentResource) {
            const parentField = form.querySelector(`[name="${parentResource === "proyectos" ? "proyecto" : "sprint"}"]`);
            if (parentField) parentField.disabled = true;
        }
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const errorElement = form.closest(".card-body").querySelector("[data-api-error]");
            const submitButton = form.querySelector('button[type="submit"]');
            submitButton.disabled = true;
            errorElement.classList.add("d-none");
            form.querySelectorAll("[data-field-error]").forEach((item) => item.textContent = "");
            const payload = {};
            for (const field of fields) {
                const input = form.elements[field.name];
                if (!input) continue;
                if (field.type === "checkbox") payload[field.name] = input.checked;
                else if (field.type === "relation") payload[field.name] = input.value ? Number(input.value) : null;
                else if (field.type === "date") payload[field.name] = input.value || null;
                else payload[field.name] = input.value;
            }
            if (!recordId && parentResource === "proyectos") payload.proyecto = Number(parentId);
            if (!recordId && parentResource === "sprints") payload.sprint = Number(parentId);
            try {
                const result = await apiRequest(endpoint(resource, recordId || null), {
                    method: recordId ? "PATCH" : "POST",
                    body: payload,
                });
                if (recordId) window.location.assign(webPath(resource, recordId));
                else if (parentResource === "proyectos") window.location.assign(webPath("proyectos", parentId));
                else if (parentResource === "sprints") window.location.assign(webPath("sprints", parentId));
                else window.location.assign(webPath(resource, result.id));
            } catch (error) {
                if (error.payload && typeof error.payload === "object") {
                    for (const [name, messages] of Object.entries(error.payload)) {
                        const fieldError = form.querySelector(`[data-field-error="${CSS.escape(name)}"]`);
                        if (fieldError) fieldError.textContent = Array.isArray(messages) ? messages.join(" ") : String(messages);
                    }
                }
                showError(errorElement, error);
            } finally {
                submitButton.disabled = false;
            }
        });
    }

    async function setupDelete(form) {
        const resource = form.dataset.apiResource;
        const id = form.dataset.apiId;
        const record = await apiRequest(endpoint(resource, id));
        const label = record.nombre || record.titulo || record.codigo || `registro #${id}`;
        document.querySelector("[data-api-delete-label]").textContent = label;
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const errorElement = form.parentElement.querySelector("[data-api-error]");
            const submitButton = form.querySelector('button[type="submit"]');
            submitButton.disabled = true;
            errorElement.classList.add("d-none");
            try {
                await apiRequest(endpoint(resource, id), { method: "DELETE" });
                window.location.assign(`/${resource}/`);
            } catch (error) {
                showError(errorElement, error);
            } finally {
                submitButton.disabled = false;
            }
        });
    }

    async function run() {
        try {
            await setupFilterOptions();
            const list = document.querySelector("[data-api-list]");
            if (list) await renderList(list);
            await loadDetail();
            const dashboard = document.querySelector("[data-api-dashboard]");
            if (dashboard) await loadDashboard();
            const form = document.querySelector("[data-api-form]");
            if (form) await renderForm(form);
            const deleteForm = document.querySelector("[data-api-delete]");
            if (deleteForm) await setupDelete(deleteForm);
        } catch (error) {
            pageError(error);
        }
    }

    document.addEventListener("DOMContentLoaded", run);
})();
