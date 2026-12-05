from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse, reverse_lazy
from django.views.generic import TemplateView


class ApiPageView(TemplateView):
    page_resource = ""
    page_action = ""
    active_section = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "api_resource": self.page_resource,
                "api_record_id": self.kwargs.get("pk", ""),
                "page_action": self.page_action,
                "active_section": self.active_section,
            }
        )
        return context


class DashboardView(ApiPageView):
    template_name = "api/inicio.html"
    page_action = "dashboard"
    active_section = "inicio"


class ProyectoListView(ApiPageView):
    template_name = "api/proyectos/lista.html"
    page_resource = "proyectos"
    page_action = "list"
    active_section = "proyectos"


class ProyectoDetailView(ApiPageView):
    template_name = "api/proyectos/detalle.html"
    page_resource = "proyectos"
    page_action = "detail"
    active_section = "proyectos"


class SprintListView(ApiPageView):
    template_name = "api/sprints/lista.html"
    page_resource = "sprints"
    page_action = "list"
    active_section = "sprints"


class SprintDetailView(ApiPageView):
    template_name = "api/sprints/detalle.html"
    page_resource = "sprints"
    page_action = "detail"
    active_section = "sprints"


class TareaListView(ApiPageView):
    template_name = "api/tareas/lista.html"
    page_resource = "tareas"
    page_action = "list"
    active_section = "tareas"


class TareaDetailView(ApiPageView):
    template_name = "api/tareas/detalle.html"
    page_resource = "tareas"
    page_action = "detail"
    active_section = "tareas"


class PersonaListView(ApiPageView):
    template_name = "api/personas/lista.html"
    page_resource = "personas"
    page_action = "list"
    active_section = "personas"


class PersonaDetailView(ApiPageView):
    template_name = "api/personas/detalle.html"
    page_resource = "personas"
    page_action = "detail"
    active_section = "personas"


class ApiFormPageView(LoginRequiredMixin, ApiPageView):
    template_name = "api/formulario.html"
    page_action = "form"
    login_url = reverse_lazy("web:login")
    form_title = ""
    cancel_route = ""
    parent_resource = ""
    parent_kwarg = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        parent_id = self.kwargs.get(self.parent_kwarg, "") if self.parent_kwarg else ""
        if self.kwargs.get("pk"):
            cancel_url = reverse(
                self.cancel_route,
                kwargs={"pk": self.kwargs["pk"]},
            )
        elif self.parent_resource == "proyectos":
            cancel_url = reverse(
                "web:proyecto_detalle",
                kwargs={"pk": parent_id},
            )
        elif self.parent_resource == "sprints":
            cancel_url = reverse(
                "web:sprint_detalle",
                kwargs={"pk": parent_id},
            )
        else:
            cancel_url = reverse(self.cancel_route)
        context.update(
            {
                "titulo_formulario": self.form_title,
                "cancel_url": cancel_url,
                "api_parent_resource": self.parent_resource,
                "api_parent_id": parent_id,
            }
        )
        return context


class ProyectoCreateView(ApiFormPageView):
    page_resource = "proyectos"
    active_section = "proyectos"
    form_title = "Crear proyecto"
    cancel_route = "web:proyecto_lista"


class ProyectoUpdateView(ApiFormPageView):
    page_resource = "proyectos"
    active_section = "proyectos"
    form_title = "Editar proyecto"
    cancel_route = "web:proyecto_detalle"


class SprintCreateView(ApiFormPageView):
    page_resource = "sprints"
    active_section = "sprints"
    form_title = "Crear sprint"
    cancel_route = "web:sprint_lista"


class SprintCreateForProjectView(SprintCreateView):
    parent_resource = "proyectos"
    parent_kwarg = "project_pk"


class SprintUpdateView(ApiFormPageView):
    page_resource = "sprints"
    active_section = "sprints"
    form_title = "Editar sprint"
    cancel_route = "web:sprint_detalle"


class TareaCreateView(ApiFormPageView):
    page_resource = "tareas"
    active_section = "tareas"
    form_title = "Crear tarea"
    cancel_route = "web:tarea_lista"


class TareaCreateForSprintView(TareaCreateView):
    parent_resource = "sprints"
    parent_kwarg = "sprint_pk"


class TareaUpdateView(ApiFormPageView):
    page_resource = "tareas"
    active_section = "tareas"
    form_title = "Editar tarea"
    cancel_route = "web:tarea_detalle"


class PersonaCreateView(ApiFormPageView):
    page_resource = "personas"
    active_section = "personas"
    form_title = "Crear persona"
    cancel_route = "web:persona_lista"


class PersonaUpdateView(ApiFormPageView):
    page_resource = "personas"
    active_section = "personas"
    form_title = "Editar persona"
    cancel_route = "web:persona_detalle"


class ApiDeletePageView(LoginRequiredMixin, ApiPageView):
    template_name = "api/confirmar_eliminacion.html"
    page_action = "delete"
    login_url = reverse_lazy("web:login")
    delete_title = ""
    cancel_route = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "titulo_eliminacion": self.delete_title,
                "cancel_url": reverse(
                    self.cancel_route,
                    kwargs={"pk": self.kwargs["pk"]},
                ),
            }
        )
        return context


class ProyectoDeleteView(ApiDeletePageView):
    page_resource = "proyectos"
    active_section = "proyectos"
    delete_title = "Eliminar proyecto"
    cancel_route = "web:proyecto_detalle"


class SprintDeleteView(ApiDeletePageView):
    page_resource = "sprints"
    active_section = "sprints"
    delete_title = "Eliminar sprint"
    cancel_route = "web:sprint_detalle"


class TareaDeleteView(ApiDeletePageView):
    page_resource = "tareas"
    active_section = "tareas"
    delete_title = "Eliminar tarea"
    cancel_route = "web:tarea_detalle"


class PersonaDeleteView(ApiDeletePageView):
    page_resource = "personas"
    active_section = "personas"
    delete_title = "Eliminar persona"
    cancel_route = "web:persona_detalle"
