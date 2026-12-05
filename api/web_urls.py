from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView

from . import frontend_views as web_views

app_name = "web"

urlpatterns = [
    path("", web_views.DashboardView.as_view(), name="inicio"),
    path(
        "login/",
        LoginView.as_view(
            template_name="api/auth/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path(
        "logout/",
        LogoutView.as_view(next_page="web:inicio"),
        name="logout",
    ),
    path("proyectos/", web_views.ProyectoListView.as_view(), name="proyecto_lista"),
    path(
        "proyectos/nuevo/",
        web_views.ProyectoCreateView.as_view(),
        name="proyecto_crear",
    ),
    path(
        "proyectos/<int:pk>/",
        web_views.ProyectoDetailView.as_view(),
        name="proyecto_detalle",
    ),
    path(
        "proyectos/<int:pk>/editar/",
        web_views.ProyectoUpdateView.as_view(),
        name="proyecto_editar",
    ),
    path(
        "proyectos/<int:pk>/eliminar/",
        web_views.ProyectoDeleteView.as_view(),
        name="proyecto_eliminar",
    ),
    path(
        "proyectos/<int:project_pk>/sprints/nuevo/",
        web_views.SprintCreateForProjectView.as_view(),
        name="sprint_crear_proyecto",
    ),
    path("sprints/", web_views.SprintListView.as_view(), name="sprint_lista"),
    path(
        "sprints/nuevo/",
        web_views.SprintCreateView.as_view(),
        name="sprint_crear",
    ),
    path(
        "sprints/<int:pk>/",
        web_views.SprintDetailView.as_view(),
        name="sprint_detalle",
    ),
    path(
        "sprints/<int:pk>/editar/",
        web_views.SprintUpdateView.as_view(),
        name="sprint_editar",
    ),
    path(
        "sprints/<int:pk>/eliminar/",
        web_views.SprintDeleteView.as_view(),
        name="sprint_eliminar",
    ),
    path(
        "sprints/<int:sprint_pk>/tareas/nueva/",
        web_views.TareaCreateForSprintView.as_view(),
        name="tarea_crear_sprint",
    ),
    path("tareas/", web_views.TareaListView.as_view(), name="tarea_lista"),
    path(
        "tareas/nueva/",
        web_views.TareaCreateView.as_view(),
        name="tarea_crear",
    ),
    path(
        "tareas/<int:pk>/",
        web_views.TareaDetailView.as_view(),
        name="tarea_detalle",
    ),
    path(
        "tareas/<int:pk>/editar/",
        web_views.TareaUpdateView.as_view(),
        name="tarea_editar",
    ),
    path(
        "tareas/<int:pk>/eliminar/",
        web_views.TareaDeleteView.as_view(),
        name="tarea_eliminar",
    ),
    path("personas/", web_views.PersonaListView.as_view(), name="persona_lista"),
    path(
        "personas/nueva/",
        web_views.PersonaCreateView.as_view(),
        name="persona_crear",
    ),
    path(
        "personas/<int:pk>/",
        web_views.PersonaDetailView.as_view(),
        name="persona_detalle",
    ),
    path(
        "personas/<int:pk>/editar/",
        web_views.PersonaUpdateView.as_view(),
        name="persona_editar",
    ),
    path(
        "personas/<int:pk>/eliminar/",
        web_views.PersonaDeleteView.as_view(),
        name="persona_eliminar",
    ),
]
